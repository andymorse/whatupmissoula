# Deployment — single-host VPS (host Caddy + Docker pipeline)

Target: one low-spec US VPS running Ubuntu LTS, Caddy serving the rendered
static site, the weekly pipeline running as a one-shot Docker container.
Public surface is **static files only** — no app runtime, no database, no
secrets reachable from the internet.

## 0. Provision

**Provider:** Hetzner Cloud (US — Ashburn or Hillsboro). A `CPX11` (2 vCPU,
2 GB RAM) is plenty; Chromium during the weekly run is the only spiky load
and there's no concurrent traffic to worry about.

- OS: Ubuntu 24.04 LTS
- Add your SSH public key during creation
- Note the public IPv4 (you'll need it for DNS)

## 1. Initial hardening (as root, first SSH in)

This box is operated as **root over SSH (key-only)** — it's single-purpose,
so there's no benefit to a sudo dance. The pipeline still runs **non-root
inside the container** (uid 1000, see step 5), which is where the actual
untrusted work happens. A named admin user / SSO can be layered on later
without touching anything below.

```bash
# Patch + auto-updates
apt update && apt -y full-upgrade
apt -y install ufw fail2ban unattended-upgrades curl
dpkg-reconfigure --priority=low unattended-upgrades   # enable

# SSH: key-only. PermitRootLogin prohibit-password = root may log in by SSH
# key but never by password.
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
systemctl reload ssh

# Firewall: only SSH, HTTP, HTTPS
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# fail2ban defaults are fine for SSH brute-force
systemctl enable --now fail2ban
```

## 2. Install Docker

```bash
# Docker official repo (apt's docker.io is older and we want compose v2)
curl -fsSL https://get.docker.com | sh
docker --version && docker compose version
```

## 3. DNS

In your registrar's DNS panel:

| Type | Host | Value           | TTL  |
|------|------|------------------|------|
| A    | @    | `<VPS IPv4>`    | 300  |
| A    | www  | `<VPS IPv4>`    | 300  |

Wait for propagation (`dig whatsupmissoula.com +short` should return your VPS IP).
Caddy won't be able to provision a cert until DNS resolves.

**If the domain is on Cloudflare, set the record to DNS-only (grey cloud),
not proxied (orange cloud).** Proxied, `dig` returns Cloudflare's IPs instead
of the VPS, Caddy's Let's Encrypt challenge can't validate against the origin,
and the browser gets a TLS / connection error. DNS-only points straight at the
VPS so Caddy issues its own cert. (Keeping the proxy is possible but needs a
Cloudflare Origin Certificate + SSL mode "Full (strict)" — out of scope here.)
Verify with the authoritative resolver, which skips local cache:
`dig +short whatsupmissoula.com @1.1.1.1` should equal `curl -s4 ifconfig.me`
on the VPS.

## 4. Clone + configure

```bash
mkdir -p /srv/wum
cd /srv/wum
git clone https://git.morse406.com/FractionalIT/WhatsUpMissoula.git .

# Secrets (host file, mode 600). docker-compose mounts this read-only into
# the pipeline container; Caddy reads WUM_DOMAIN / WUM_TLS_EMAIL from it.
cp .env.example .env
chmod 600 .env
nano .env   # fill IMAP_*, ANTHROPIC_API_KEY, WUM_DOMAIN, WUM_TLS_EMAIL

# Pipeline config (real stores list; gitignored).
cp pipeline/config.example.yaml pipeline/config.yaml
nano pipeline/config.yaml   # confirm stores list is current
```

## 5. Build the pipeline + bring up Caddy

The pipeline container drops to a non-root user (uid 1000) so a bug or SSRF
in the weekly job can't touch the image. That user has to read the mounted
`.env`, which is mode 600 — so **`.env` must be owned by uid 1000 on the
host**, even though you operate as root. The same applies to the **`drops/`**
folder: the pipeline *moves* processed manual flyers into `drops/_archive/`,
so uid 1000 needs write access to the whole drops tree. These are the two
ownership changes the deploy needs.

```bash
cd /srv/wum

# Hand the 600 secret to uid 1000 so the in-container user can read it.
chown 1000:1000 .env
chmod 600 .env

# Manual-drop folder is a writable surface: the pipeline archives processed
# flyers into drops/_archive/, so uid 1000 must own the whole drops tree.
# (Uploads via SFTP land as root; the container still needs to move them.)
chown -R 1000:1000 drops

# Live site + pipeline state (price DB, backup snapshot) are host folders the
# container writes as uid 1000. Host Caddy reads site/output; the backup user
# reads pipeline/state/backup. Both stay world-readable (755/644): it's all
# public data.
mkdir -p site/output pipeline/state
chown -R 1000:1000 site/output pipeline/state

docker compose build pipeline    # builds the python + chromium image (~5 min first time)
```

**Caddy runs on the host, not in Docker**, from Caddy's own apt repo, so it
gets security updates through `unattended-upgrades` with the rest of the OS
and runs as the unprivileged `caddy` user under systemd. The repo's
`Caddyfile` stays the single source of config; `/etc/caddy/Caddyfile` is a
one-line stub that imports it.

```bash
# Caddy's official apt repo (https://caddyserver.com/docs/install#debian-ubuntu-raspbian)
apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
  | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
  > /etc/apt/sources.list.d/caddy-stable.list
apt update && apt install -y caddy

# Let unattended-upgrades update Caddy too (it only does Ubuntu's own repos
# by default).
echo 'Unattended-Upgrade::Origins-Pattern { "site=dl.cloudsmith.io,component=main"; };' \
  > /etc/apt/apt.conf.d/52caddy-unattended

# Config: stub that imports /srv/wum/Caddyfile, plus ONLY the two env values
# Caddy needs (never point it at /srv/wum/.env, which holds the AI key).
cp deploy/caddy/Caddyfile /etc/caddy/Caddyfile
cp deploy/caddy/wum.env.example /etc/caddy/wum.env && nano /etc/caddy/wum.env
mkdir -p /etc/systemd/system/caddy.service.d
cp deploy/caddy/wum.conf /etc/systemd/system/caddy.service.d/wum.conf
systemctl daemon-reload
caddy validate --config /etc/caddy/Caddyfile --envfile /etc/caddy/wum.env
systemctl restart caddy

# Watch the cert handshake — should see "certificate obtained successfully"
journalctl -u caddy -f
```

Two traps worth knowing, both learned the hard way:

- **Don't `chown -R` the whole `/srv/wum`.** It would also re-own the hidden
  `.git` dir, and git (running as root) then refuses with "dubious ownership."
  Only the two writable surfaces need uid 1000 — `.env` and `drops/` — and you
  chown them individually (never the repo root). The rest of the repo stays
  owned by root; `config.yaml` and other tracked files are mode 644, readable
  by the container user as-is. (`site/output/` and `pipeline/state/` are
writable surfaces too; they're the bind mounts for the live site and the
price DB, created and chowned in the block above.) (Symptom of a missed `drops/` chown: the weekly
  run renders the draft fine but crashes at the end with `PermissionError`
  moving the flyer into `drops/_archive/`.)
- **Never set `WUM_UID`/`WUM_GID` to 0.** The image defaults them to 1000
  (see `docker-compose.yml`), which matches the `.env` owner above, so you
  don't touch them at all. The build deliberately *refuses* uid/gid 0 —
  running the pipeline as root would defeat the non-root hardening. (An older
  version of this guide auto-wrote `WUM_UID=$(id -u)`; as root that's `0` and
  it breaks the build. It's gone now — don't reintroduce it.)

The first hit at `https://<domain>` will 404 (`site/output` is empty until the
first publish). That's expected — Caddy is up, the site just hasn't been built yet.

## 6. First draft + publish

```bash
# Build the weekly draft (reads mailbox, fetches flyers, calls Claude, renders).
# --notify also emails the "draft ready" summary; drop it to render silently.
docker compose run --rm pipeline python run.py --notify

# Eyeball the draft — it's in the wum_drafts volume; easiest way is to render
# it to a tmp dir on the host and scp / cat, or just trust the next step and
# promote, then iterate if it looks wrong.
docker compose run --rm pipeline python run.py --publish
```

After publish, `https://<domain>` serves the rendered site.

## 7. Weekly schedule (systemd timer)

**Wednesday 08:00 Missoula time.** The run renders a DRAFT and emails you that
it's ready; publishing stays a manual step (the review gate).

The units live in the repo at `deploy/systemd/`, so they're version-controlled
rather than typed into `crontab -e` on the box:

```bash
cd /srv/wum
cp deploy/systemd/wum-weekly.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now wum-weekly.timer

# Confirm when it will actually fire (shown in the box's local time = UTC)
systemctl list-timers wum-weekly.timer
```

Verify, watch, and run it by hand:

```bash
systemd-analyze calendar "Wed *-*-* 08:00:00 America/Denver"  # next few firings
journalctl -u wum-weekly.service -f                            # live log
journalctl -u wum-weekly.service -n 200 --no-pager             # last run
systemctl start wum-weekly.service                             # run now, off-schedule
```

### Why 08:00 Wednesday

Measured over 8 weeks of real mail, not guessed — arrival times in Mountain:

| Store | Lands |
|---|---|
| Good Food Store | Tue ~22:15 |
| Rosauers | Tue ~23:00 |
| Yoke's (both locations) | Wed ~06:05 |

08:00 clears the last arrival by about two hours. Albertsons comes from Flipp,
which posts the new ad Tuesday. **Don't move this earlier than ~07:00** or
Yoke's will start missing the window. Re-measure if a store changes its send
time — the query is in the git history for this section's commit.

### Why a timer instead of crontab

`OnCalendar` takes a timezone. The VPS clock is UTC, so a plain crontab line
would drift an hour every time Mountain flips between MDT and MST — the job
would quietly start running at 07:00 local each winter. systemd resolves the
zone at each firing (verified: 14:00 UTC in summer, 15:00 UTC after the
November change — both 08:00 Mountain). You also get `journalctl` instead of a
hand-rotated logfile, and `Persistent=true` catches a week the box was down.

The timezone suffix needs systemd ≥ 252 (Ubuntu 24.04 ships 255). On anything
older, fall back to crontab with an explicit `CRON_TZ`:

```cron
CRON_TZ=America/Denver
0 8 * * 3  cd /srv/wum && /usr/bin/docker compose run --rm pipeline python run.py --notify >> /var/log/wum.log 2>&1
```

### The review email

`--notify` sends a plain-text summary (`pipeline/notify.py`) over SMTP on the
same Gmail account the pipeline already reads with IMAP — no new secret, no new
dependency. It lists deals per store, flags stores that came back thin or
missing entirely (the tell for a broken fetcher), and prints the publish
command. Recipient is `REVIEW_NOTIFY_EMAIL` in `.env`, falling back to
`IMAP_USER` — set it to a personal address if you don't want the mailbox
emailing itself.

**Replying to it does nothing.** Approval-by-reply is Phase 2 in
[the automation plan](automation-and-civic-plan.md) and needs a nonce plus a
sender allowlist before it's safe to wire up.

### Publishing

```bash
cd /srv/wum && docker compose run --rm pipeline python run.py --publish
```

Folding `--publish` into the timer is deliberately **not** the next step — it
would put unreviewed AI output on the live site every week. Build Phase 2 first.

## 8. Code updates

```bash
ssh root@<ip>
cd /srv/wum
git pull
docker compose build pipeline    # only if pipeline/ changed
systemctl reload caddy           # only if Caddyfile changed (zero downtime)
```
## 8b Code updates without re-reading the ads

Reuses the published deals verbatim (no email fetch, no vision pass) and
re-fetches the events (library programs) and the YMCA schedule on /regulars/
so they stay current.

```
cd /srv/wum && git pull && docker compose build pipeline
docker compose run --rm pipeline python run.py --rerender
docker compose run --rm pipeline python run.py --publish
```

The next cron tick (or a manual `docker compose run --rm pipeline …`) picks
up new code. Caddy keeps serving the existing site through the update.

Three different "updates" that are easy to confuse:
- **Pipeline code changed** (`pipeline/`, templates) → `docker compose build pipeline`.
  Templates are baked into the image, so a `git pull` alone is not enough.
- **Caddyfile changed** (CSP, headers, routing) → `systemctl reload caddy`.
  Host Caddy imports the repo's file directly, so it's just a reload. If the
  reload fails, Caddy keeps running the old config; check `journalctl -u caddy`.
- **Caddy version update** (new Caddy release) → see below.

### Updating Caddy itself

Nothing to do: Caddy comes from its apt repo, and `unattended-upgrades`
installs new releases with the nightly OS patches (§5 adds the repo to its
allow-list). To update by hand right now:

```bash
apt update && apt install --only-upgrade caddy   # restarts Caddy; certs persist in /var/lib/caddy
caddy version
```

### One-time: moving Caddy out of Docker (Dec 2026 migration)

**Step-by-step checklist with tick boxes: [moving-caddy-out-of-docker.md](moving-caddy-out-of-docker.md).**

Only for a box set up before this change (Caddy in the `wum-caddy` container,
site and state in Docker volumes). Takes about 10 minutes; the site is down only for
the seconds between stopping the container and starting host Caddy.

```bash
cd /srv/wum
docker volume ls | grep wum      # note the real names, normally wum_wum_site / wum_wum_state

# 1. Install host Caddy + config exactly as in §5 (apt repo, stub, wum.env,
#    drop-in), but DON'T restart it yet; the container still holds :80/:443.
#    (apt's first auto-start of caddy will fail on the busy ports; that's fine.)

# 2. Pull the new code and copy the volumes into the new host folders.
git pull
mkdir -p site/output pipeline/state
docker run --rm -v wum_wum_site:/from:ro  -v /srv/wum/site/output:/to    alpine cp -a /from/. /to/
docker run --rm -v wum_wum_state:/from:ro -v /srv/wum/pipeline/state:/to alpine cp -a /from/. /to/
chown -R 1000:1000 site/output pipeline/state

# 3. Swap: stop the container, start host Caddy (it issues fresh certs in seconds).
docker rm -f wum-caddy
systemctl restart caddy
journalctl -u caddy -n 50 --no-pager   # look for "certificate obtained successfully"
curl -sI https://$(grep ^WUM_DOMAIN /etc/caddy/wum.env | cut -d= -f2)/ | head -1

# 4. Rebuild the pipeline (compose changed) and republish so /api/ and the
#    open data appear.
docker compose build pipeline
docker compose run --rm pipeline python run.py --rerender
docker compose run --rm pipeline python run.py --publish

# 5. Once the site looks right, remove the old volumes.
docker volume rm wum_wum_site wum_wum_state wum_caddy_data wum_caddy_config
```

**Rollback** (before step 5): `systemctl stop caddy && systemctl disable caddy`,
`git checkout <previous commit>`, `docker compose up -d caddy`. The old volumes
are untouched until step 5.

## 9. Backup

**The one thing that can't be rebuilt is the price history**
(`pipeline/state/prices.sqlite`); every week not saved is gone for good.
Everything else rebuilds: the site from a publish, certs by Caddy on start,
config from git.

Each publish writes a consistent snapshot to `pipeline/state/backup/prices.sqlite`
(written to a temp file, then renamed, so a pull never sees half a file).
A box at home **pulls** it over NetBird. The VPS never holds credentials for
anything at home, so a compromised VPS can't reach the home network.
(Last-resort fallback: the public `/data/prices.sqlite` is also a full copy as
of the last publish.)

### On the VPS (as root)

```bash
# Backup user: no password, can only rsync state/backup/ read-only.
adduser --disabled-password --gecos "" wumbackup
which rrsync                     # ships with Ubuntu's rsync package
install -d -m 700 -o wumbackup -g wumbackup /home/wumbackup/.ssh
# Paste the home box's PUBLIC key (wum_backup.pub) into the line below.
# from= pins it to the home box's NetBird IP; restrict kills forwarding/pty.
echo 'restrict,from="<HOME_NETBIRD_IP>",command="/usr/bin/rrsync -ro /srv/wum/pipeline/state/backup/" ssh-ed25519 AAAA... wum-backup' \
  > /home/wumbackup/.ssh/authorized_keys
chown wumbackup:wumbackup /home/wumbackup/.ssh/authorized_keys
chmod 600 /home/wumbackup/.ssh/authorized_keys

# Firewall: wum01 uses Hetzner's cloud firewall, not ufw. That firewall can't
# filter traffic inside NetBird's tunnel (it only sees encrypted WireGuard UDP),
# so access over NetBird is controlled by the NetBird policy plus the key's
# from= / rrsync restrictions above. No firewall rule needed for the backup.
# (If ufw is ever enabled on the host: ufw allow in on wt0 from <HOME_NETBIRD_IP> to any port 22 proto tcp)
```

### NetBird (in the dashboard): this is the real isolation

- **Delete or disable the "Default" All ↔ All policy.** NetBird ships with
  every peer able to reach every other peer in both directions; left on, a
  compromised VPS could reach the home box and everything else on the mesh.
- Put the VPS in a group like `wum-vps` and the backup box in `home-backup`.
- Add one policy: `home-backup` → `wum-vps`, **TCP 22 only, not bidirectional**.
- Leave NetBird's own SSH server feature off on the VPS.
- Check from the VPS: `nc -zv <HOME_NETBIRD_IP> 22` should fail.

### On the home backup box

Use a dedicated unprivileged user. Copy `scripts/wum-backup-pull` there
(it has no other dependencies besides rsync, ssh, python3).

```bash
ssh-keygen -t ed25519 -f ~/.ssh/wum_backup -N "" -C wum-backup   # → paste .pub on the VPS
ssh-keyscan <VPS_NETBIRD_IP> >> ~/.ssh/known_hosts                # then verify the fingerprint
WUM_BACKUP_HOST=<VPS_NETBIRD_IP> ./wum-backup-pull                 # first run by hand
# Daily, e.g. crontab -e:
# 30 3 * * * WUM_BACKUP_HOST=<VPS_NETBIRD_IP> $HOME/bin/wum-backup-pull >> $HOME/backups/wum/pull.log 2>&1
```

It keeps a dated copy each time the DB changes, keeps every copy for a year
(always the newest 10), and refuses a pulled file that isn't a valid database
with the expected tables, so a tampered or corrupted snapshot can't push out
the good history. Worth adding: point the home box's own off-site backup
at `~/backups/wum/dated/`.

## 10. Operational notes

- **Logs:** `journalctl -u caddy -f` for the web server; `/var/log/wum.log`
  for the weekly job (or `docker compose logs pipeline` if you ran it ad hoc).
- **Disk usage:** Chromium images + Python deps take ~600 MB. Drafts + output
  are trivial. The cron job pulls flyer images via Claude vision — that's all
  in-memory, no disk growth.
- **Headless Chromium in containers:** pipeline/web_flyer.py already passes
  `--no-sandbox`, which is required when not running with user namespacing.
- **Manual flyer drop (one-shot, on the VPS):** `docker compose run --rm
  -v ~/flyers:/flyers pipeline python run.py --images /flyers --store "Costco"`.
- **Manual flyer drop (from your laptop):** `scripts/wum-drop <Store> <file…>`
  scp's a flyer into `/srv/wum/drops/<Store>/` for the next run to merge. It
  authenticates through the 1Password SSH agent, reads the VPS host from the
  `op` CLI (no hardcoded IP), and chowns the store folder to uid 1000 so the
  archive step doesn't hit the `drops/` PermissionError. See the header of
  `scripts/wum-drop` (or `wum-drop --help`) for one-time setup.
