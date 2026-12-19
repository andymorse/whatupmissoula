# Moving Caddy out of Docker: checklist

One-time job on **wum01** (`/srv/wum`), written 2026-12-19. Do it in **one
sitting**, and **before the Wednesday 08:00 run**. The new code writes the site
to `site/output`, but the old Docker Caddy serves the old volume, so stopping
halfway leaves the live site frozen.

Time: about 30 minutes for Part A plus Part B. The site is only down for a few
seconds, in step A5.

Background and reasoning: `docs/deploy.md` §5 (host Caddy), §8 (migration),
§9 (backup).

---

## Part A: move Caddy (VPS, as root)

### A1. Pull the new code and check the volume names

```bash
ssh root@wum01
cd /srv/wum
git pull
docker volume ls | grep wum
```

You should see `wum_wum_site`, `wum_wum_state`, `wum_caddy_data`,
`wum_caddy_config`. **If the names differ, use yours in A4 and A8.**

- [ ] Pulled, volume names noted

### A2. Install Caddy from its apt repo (don't start it yet)

```bash
apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
  | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
  > /etc/apt/sources.list.d/caddy-stable.list
apt update && apt install -y caddy
```

apt tries to start Caddy and **it will fail** because the Docker container
still holds ports 80/443. That's expected.

Let automatic updates cover Caddy too:

```bash
echo 'Unattended-Upgrade::Origins-Pattern { "site=dl.cloudsmith.io,component=main"; };' \
  > /etc/apt/apt.conf.d/52caddy-unattended
```

- [ ] Caddy installed, unattended-upgrades file written

### A3. Point Caddy at the repo's config

```bash
cp deploy/caddy/Caddyfile /etc/caddy/Caddyfile        # one line: import /srv/wum/Caddyfile
grep -E '^WUM_(DOMAIN|TLS_EMAIL)=' .env > /etc/caddy/wum.env   # just these two values
cat /etc/caddy/wum.env                                 # check: exactly 2 lines, no secrets
mkdir -p /etc/systemd/system/caddy.service.d
cp deploy/caddy/wum.conf /etc/systemd/system/caddy.service.d/wum.conf
systemctl daemon-reload
caddy validate --config /etc/caddy/Caddyfile --envfile /etc/caddy/wum.env
```

`validate` should end with `Valid configuration`.

- [ ] `wum.env` has only WUM_DOMAIN + WUM_TLS_EMAIL
- [ ] `caddy validate` passes

### A4. Copy the site and state out of the Docker volumes

```bash
mkdir -p site/output pipeline/state
docker run --rm -v wum_wum_site:/from:ro  -v /srv/wum/site/output:/to    alpine cp -a /from/. /to/
docker run --rm -v wum_wum_state:/from:ro -v /srv/wum/pipeline/state:/to alpine cp -a /from/. /to/
chown -R 1000:1000 site/output pipeline/state
ls site/output | head      # should show index.html, events/, static/ …
```

Only chown these two folders. **Never `chown -R` all of /srv/wum**, because that breaks git.

- [ ] `site/output` has the site in it

### A5. Swap (the few seconds of downtime)

```bash
docker rm -f wum-caddy
systemctl enable --now caddy
systemctl restart caddy
journalctl -u caddy -n 50 --no-pager    # look for "certificate obtained successfully"
```

- [ ] Caddy running: `systemctl status caddy` shows active

### A6. Check the live site

```bash
D=$(grep ^WUM_DOMAIN /etc/caddy/wum.env | cut -d= -f2)
curl -sI https://$D/ | head -1                    # HTTP/2 200
curl -sI https://$D/ | grep -i strict-transport   # security headers still there
```

Then open the site in a browser. It should look exactly like before.

- [ ] 200 + headers, site looks right

### A7. Rebuild the pipeline and publish (turns on /api/ and the price DB)

```bash
docker compose build pipeline
docker compose run --rm pipeline python run.py --rerender
docker compose run --rm pipeline python run.py --publish
```

The publish should print a line starting `Open data: recorded … deal(s)`.

```bash
curl -s https://$D/api/v1/index.json | head -20
curl -sI https://$D/api/v1/deals.json | grep -i access-control   # Access-Control-Allow-Origin: *
ls -l pipeline/state/ pipeline/state/backup/                     # prices.sqlite in both
```

Check in a browser: footer has **API & open data**, and `/api/` loads.

- [ ] Publish printed the "Open data" line
- [ ] `/api/` page + `/api/v1/index.json` load
- [ ] `pipeline/state/backup/prices.sqlite` exists

### A8. Clean up (only when everything above is ticked)

```bash
docker volume rm wum_wum_site wum_wum_state wum_caddy_data wum_caddy_config
docker image rm caddy:2-alpine 2>/dev/null || true
```

- [ ] Old volumes removed

### If something goes wrong (before A8)

The old volumes are untouched until A8, so you can go back:

```bash
systemctl disable --now caddy
git checkout ec8d68a -- docker-compose.yml Caddyfile   # the version before the move
docker compose up -d caddy
```

Both files have to go back together: the new Caddyfile serves
`/srv/wum/site/output`, which doesn't exist inside the old container. Once
you're ready to retry: `git checkout master -- docker-compose.yml Caddyfile`.

---

## Part B: price DB backup over NetBird

Can be done right after Part A or another day, but soon: the history can't
be rebuilt.

### B1. NetBird dashboard (do this first; it's the real isolation)

- [ ] **Delete or disable the "Default" All ↔ All policy.** Left on, a
      compromised VPS can reach your home box.
- [ ] Groups: VPS in `wum-vps`, backup box in `home-backup`
- [ ] One policy: `home-backup` → `wum-vps`, **TCP 22, not bidirectional**
- [ ] NetBird's own SSH feature off on the VPS
- [ ] Note both NetBird IPs: VPS = `__________`, home box = `__________`

### B2. Home box: make the key

As a dedicated unprivileged user on the backup box:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/wum_backup -N "" -C wum-backup
cat ~/.ssh/wum_backup.pub        # copy this for B3
```

- [ ] Key made

### B3. VPS: read-only backup user

```bash
adduser --disabled-password --gecos "" wumbackup
which rrsync                     # should print /usr/bin/rrsync
install -d -m 700 -o wumbackup -g wumbackup /home/wumbackup/.ssh
nano /home/wumbackup/.ssh/authorized_keys
```

Put **one line** in it, with your home NetBird IP and the key from B2:

```
restrict,from="HOME_NETBIRD_IP",command="/usr/bin/rrsync -ro /srv/wum/pipeline/state/backup/" ssh-ed25519 AAAA...your-key... wum-backup
```

```bash
chown wumbackup:wumbackup /home/wumbackup/.ssh/authorized_keys
chmod 600 /home/wumbackup/.ssh/authorized_keys
nc -zv -w 3 HOME_NETBIRD_IP 22   # from the VPS to home: this should FAIL
```

- [ ] authorized_keys has the restrict/from/command line
- [ ] No firewall change needed: wum01 uses Hetzner's cloud firewall, which can't see inside the NetBird tunnel. The NetBird policy (B1) plus the key's `from=`/rrsync line is the control.
- [ ] VPS **cannot** reach the home box

### B4. Home box: first pull, then schedule it

Copy `scripts/wum-backup-pull` from the repo to the home box (e.g.
`~/bin/wum-backup-pull`, `chmod +x`). It needs rsync, ssh and python3.

```bash
ssh-keyscan VPS_NETBIRD_IP >> ~/.ssh/known_hosts
ssh-keygen -lf <(ssh-keyscan VPS_NETBIRD_IP 2>/dev/null)   # compare with the VPS: ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
WUM_BACKUP_HOST=VPS_NETBIRD_IP ~/bin/wum-backup-pull
```

You should see `snapshot ok: N week(s), N deal(s)` and `saved new dated copy`.

Schedule it daily (`crontab -e`):

```
30 3 * * * WUM_BACKUP_HOST=VPS_NETBIRD_IP $HOME/bin/wum-backup-pull >> $HOME/backups/wum/pull.log 2>&1
```

- [ ] First pull worked, a copy is in `~/backups/wum/dated/`
- [ ] Cron line added
- [ ] (Nice to have) home box's own off-site backup includes `~/backups/wum/dated/`

---

## After

- Caddy updates itself now. A Caddyfile change from git needs only
  `systemctl reload caddy`. Logs: `journalctl -u caddy -f`.
- Still open: confirm the data license (site says CC-BY-4.0).
- This file can be deleted once it's done; the permanent reference is
  `docs/deploy.md`.
