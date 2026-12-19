"""Render a WeeklyReport into a static HTML site using Jinja2.

Output is plain files (index.html + copied static assets) — no runtime, nothing
to attack. Renders into a target directory (draft or live).
"""
from __future__ import annotations

import json
import shutil
from datetime import date as _date, datetime as _datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

from regulars import build_regulars
from schema import WeeklyReport
from settings import env as _env, load_config

LOCAL_TZ = ZoneInfo("America/Denver")  # Missoula — JSON-LD event times carry the offset


def _pretty_date(iso: str | None) -> str:
    """'2026-06-09' → 'Jun 9'. Pass through anything that isn't an ISO date."""
    if not iso:
        return ""
    try:
        d = _date.fromisoformat(iso)
    except (ValueError, TypeError):
        return iso
    return f"{d:%b} {d.day}"

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "site"
TEMPLATES = SITE / "templates"
STATIC = SITE / "static"
ROOT_ASSETS = SITE / "root"  # files served from the site root (favicons, manifest)
RECOMMENDS = SITE / "data" / "recommends.yaml"  # curated business list (not weekly data)
ABOUT = SITE / "data" / "about.yaml"             # owner-written About page (not weekly data)
LINKS = SITE / "data" / "links.yaml"             # curated city links for the footer (not weekly data)


TOP_STEALS_TARGET = 12  # page shows Top Steals in a 4-up grid; 12 = 3 full rows


def _cap_top_steals(report: WeeklyReport) -> None:
    """Trim Top Steals to a full grid so the last row is never ragged.

    Guidance asks the model for at least TOP_STEALS_TARGET; we keep that many when
    available, else fall back to the largest complete row of 4. Run after
    _curate_order, which has already floated editor's picks / WUM recommendations
    to the front — so trimming only ever drops the lowest-value extras.
    """
    n = len(report.top_steals)
    if n >= TOP_STEALS_TARGET:
        keep = TOP_STEALS_TARGET
    elif n >= 4:
        keep = (n // 4) * 4
    else:
        keep = n
    report.top_steals = report.top_steals[:keep]


def _curate_rank(item) -> int:
    """Sort key: the owner's Editor's picks first, WUM Recommendations next,
    everything else last.

    `watchlist_source == "mine"` is the owner's hand-picked list; `"ai"` are the
    household staples we surface as a "WUM Recommendation." A stable sort keeps
    the underlying value order intact *within* each group, so we reorder by
    curation without scrambling the ranking.
    """
    if not item.watchlist_hit:
        return 2
    return {"mine": 0, "ai": 1}.get(item.watchlist_source, 1)


def _curate_order(report: WeeklyReport) -> None:
    """Float curated items to the top — of Top Steals and of each store table.

    Editor's picks (the owner's own list) come first, then WUM Recommendations
    (household staples), then everything else in value order (see ai/guidance.md
    §6). Done here deterministically rather than asking the model to also own
    presentation order.
    """
    report.top_steals.sort(key=_curate_rank)
    for store in report.stores:
        store.deals.sort(key=_curate_rank)


def _base_url() -> str | None:
    """Public origin for canonical/OG/sitemap URLs, from WUM_DOMAIN (.env).

    None (e.g. a local preview render) degrades gracefully: pages render
    without canonical/og:url/og:image tags and no sitemap is written.
    """
    domain = (_env("WUM_DOMAIN") or "").strip()
    return f"https://{domain}" if domain else None


def _showtime_iso(st) -> str | None:
    """Showtime {date: '2026-06-24', time: '4:45 PM'} → ISO 8601 with offset."""
    try:
        dt = _datetime.strptime(f"{st.date} {st.time}", "%Y-%m-%d %I:%M %p")
    except (ValueError, TypeError):
        return None
    return dt.replace(tzinfo=LOCAL_TZ).isoformat()


def _events_by_venue(report: WeeklyReport) -> list[dict]:
    """Group events by venue so the page reads venue-by-venue, like the deals
    page reads store-by-store.

    Order is first appearance in report.events, not alphabetical — i.e. the
    order run.py's refresh_events adds the sources in, so nothing about venue
    order is hardcoded here.
    """
    notes = ((load_config().get("events") or {}).get("venue_notes")) or {}
    order: list[str] = []
    groups: dict[str, list] = {}
    for e in report.events or []:
        if e.venue not in groups:
            groups[e.venue] = []
            order.append(e.venue)
        groups[e.venue].append(e)
    return [{"name": v, "note": notes.get(v), "events": groups[v]} for v in order]


def _events_jsonld(report: WeeklyReport) -> dict | None:
    """schema.org Event list — feeds Google's events rich-result surface."""
    items = []
    for e in report.events:
        start = next((iso for st in e.showtimes if (iso := _showtime_iso(st))), None)
        if not start:
            continue
        ev = {
            "@type": "Event",
            "name": e.title,
            "startDate": start,
            "eventStatus": "https://schema.org/EventScheduled",
            "location": {
                "@type": "Place",
                "name": e.venue,
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "Missoula",
                    "addressRegion": "MT",
                    "addressCountry": "US",
                },
            },
        }
        if e.url:
            ev["url"] = e.url
        if e.image:
            ev["image"] = e.image
        items.append(ev)
    if not items:
        return None
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "item": ev}
            for i, ev in enumerate(items)
        ],
    }


def _site_jsonld(base_url: str | None) -> dict:
    site = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "What's Up Missoula",
        "description": "The best grocery deals and local events in Missoula, "
                       "Montana — updated every Wednesday.",
    }
    if base_url:
        site["url"] = base_url
    return site


def _recommends_jsonld(rec: dict) -> dict:
    items = []
    for b in rec.get("businesses", []):
        biz = {
            "@type": "LocalBusiness",
            "name": b["name"],
            "description": b.get("what", ""),
            "address": {
                "@type": "PostalAddress",
                "addressLocality": "Missoula",
                "addressRegion": "MT",
                "addressCountry": "US",
            },
        }
        if b.get("website"):
            biz["url"] = b["website"]
        if b.get("email"):
            biz["email"] = b["email"]
        if b.get("phone"):
            biz["telephone"] = b["phone"]
        items.append(biz)
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "item": biz}
            for i, biz in enumerate(items)
        ],
    }


def _write_sitemap_and_robots(out: Path, base_url: str | None, paths: list[str]) -> None:
    """sitemap.xml needs absolute URLs, so it's skipped without a base_url;
    robots.txt is always written (the Sitemap: line is what's conditional)."""
    robots = "User-agent: *\nAllow: /\n"
    if base_url:
        lastmod = _date.today().isoformat()
        urls = "\n".join(
            f"  <url><loc>{base_url}{p}</loc><lastmod>{lastmod}</lastmod>"
            f"<changefreq>weekly</changefreq></url>"
            for p in paths
        )
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{urls}\n</urlset>\n",
            encoding="utf-8",
        )
        robots += f"\nSitemap: {base_url}/sitemap.xml\n"
    (out / "robots.txt").write_text(robots, encoding="utf-8")


def render(report: WeeklyReport, out_dir: str | Path, *, ymca: dict | None = None) -> Path:
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    _curate_order(report)
    _cap_top_steals(report)

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        autoescape=select_autoescape(["html", "j2"]),
    )
    env.filters["prettydate"] = _pretty_date
    base_url = _base_url()
    env.globals["base_url"] = base_url
    sitemap_paths = ["/", "/events/"]

    # About page is owner-written and opt-in: nothing renders, nothing enters the
    # sitemap, and the footer link stays hidden until `published: true`. That way
    # a half-finished draft in the repo can't reach the live site by accident.
    about = {}
    if ABOUT.is_file():
        about = yaml.safe_load(ABOUT.read_text(encoding="utf-8")) or {}
    about_published = bool(about.get("published"))
    env.globals["about_published"] = about_published  # footer link, every page

    # Important Missoula Links — owner-curated, rendered in the footer of every
    # page. A missing or empty file just means no link row, so the site still
    # builds fine without it.
    footer_links = []
    if LINKS.is_file():
        footer_links = (yaml.safe_load(LINKS.read_text(encoding="utf-8")) or {}).get("links") or []
    env.globals["footer_links"] = footer_links

    # Map store name → its ad's through-date so each top-steal can show an expiry
    # (the date lives on the StoreWeek, not the TopSteal — single source of truth).
    store_dates = {s.name: s.valid_through for s in report.stores if s.valid_through}
    html = env.get_template("index.html.j2").render(
        report=report, store_dates=store_dates, jsonld=_site_jsonld(base_url))
    (out / "index.html").write_text(html, encoding="utf-8")

    # Events page → /events/index.html (served at /events/). Same report, same
    # shared assets (absolute /static paths work from the subdir).
    events_html = env.get_template("events.html.j2").render(
        report=report, venues=_events_by_venue(report), jsonld=_events_jsonld(report))
    events_dir = out / "events"
    events_dir.mkdir(parents=True, exist_ok=True)
    (events_dir / "index.html").write_text(events_html, encoding="utf-8")

    # Recommends page → /recommends/index.html. Owner-curated YAML, not part of
    # the weekly report — rendered whenever the data file has entries.
    if RECOMMENDS.is_file():
        rec = yaml.safe_load(RECOMMENDS.read_text(encoding="utf-8")) or {}
        if rec.get("businesses"):
            rec_html = env.get_template("recommends.html.j2").render(
                rec=rec, jsonld=_recommends_jsonld(rec))
            rec_dir = out / "recommends"
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "index.html").write_text(rec_html, encoding="utf-8")
            sitemap_paths.append("/recommends/")

    # Regulars → /regulars/ (places with a steady weekly schedule, from config)
    # and its fetched schedule pages under it — so far /regulars/ymca/, from
    # ymca_fetch.py via run.py. A schedule page is only rewritten when fresh
    # data came in: a failed fetch or an offline render (--sample) leaves the
    # previous one in the draft tree, so the page never blanks. ymca.json rides
    # along for debugging / a future API.
    regulars_dir = out / "regulars"
    ymca_dir = regulars_dir / "ymca"
    if ymca and ymca.get("days"):
        ymca_html = env.get_template("ymca.html.j2").render(
            ymca=ymca, updated=_datetime.now(LOCAL_TZ))
        ymca_dir.mkdir(parents=True, exist_ok=True)
        (ymca_dir / "index.html").write_text(ymca_html, encoding="utf-8")
        (ymca_dir / "ymca.json").write_text(json.dumps(ymca, indent=2), encoding="utf-8")
    # A card whose schedule page has never been built would link to a 404.
    cards = [c for c in build_regulars(load_config())
             if not c["page"] or (regulars_dir / c["page"] / "index.html").is_file()]
    if cards:
        regulars_dir.mkdir(parents=True, exist_ok=True)
        (regulars_dir / "index.html").write_text(
            env.get_template("regulars.html.j2").render(cards=cards), encoding="utf-8")
        sitemap_paths.append("/regulars/")
        sitemap_paths += [f"/regulars/{c['page']}/" for c in cards if c["page"]]

    # About page → /about/index.html. See the opt-in note above. Un-publishing
    # has to *remove* the directory, not just skip writing it: renders accumulate
    # in the draft tree, and promote() copies the draft wholesale over the live
    # root — so a leftover /about/ would stay reachable by URL after the flag was
    # turned off, unlinked and absent from the sitemap.
    about_dir = out / "about"
    if about_published:
        about_html = env.get_template("about.html.j2").render(about=about)
        about_dir.mkdir(parents=True, exist_ok=True)
        (about_dir / "index.html").write_text(about_html, encoding="utf-8")
        sitemap_paths.append("/about/")
    elif about_dir.exists():
        shutil.rmtree(about_dir)

    # API & open-data docs → /api/index.html. The JSON it documents (/api/v1/,
    # /data/, /llms.txt) is written at publish time by api.publish_data(), from
    # the reviewed data only; this page is static and renders every time.
    api_dir = out / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    (api_dir / "index.html").write_text(
        env.get_template("api.html.j2").render(), encoding="utf-8")
    sitemap_paths.append("/api/")

    _write_sitemap_and_robots(out, base_url, sitemap_paths)

    # Copy static assets (css, images) into the output tree.
    dest_static = out / "static"
    if dest_static.exists():
        shutil.rmtree(dest_static)
    shutil.copytree(STATIC, dest_static)

    # Copy root-served assets (favicons, webmanifest) to the output root so
    # browsers find /favicon.ico, /apple-touch-icon.png, /site.webmanifest, etc.
    if ROOT_ASSETS.is_dir():
        for asset in ROOT_ASSETS.iterdir():
            if asset.is_file():
                shutil.copy2(asset, out / asset.name)

    # Keep the machine-readable report alongside the page (handy + future API).
    (out / "report.json").write_text(
        json.dumps(report.to_dict(), indent=2), encoding="utf-8"
    )
    return out / "index.html"


if __name__ == "__main__":
    # Quick preview: render the bundled sample report so the look is visible
    # without needing email/API access.
    sample = json.loads((HERE / "sample_report.json").read_text())
    path = render(WeeklyReport.from_dict(sample), HERE / "drafts" / "preview")
    print(f"Rendered preview → {path}")
