#!/usr/bin/env python3
"""What's Up Missoula — weekly "AI Job" orchestrator.

  python run.py                 # full run: fetch → extract → analyze → render DRAFT
  python run.py --notify        # same, then email that the draft is ready
  python run.py --sample        # render the bundled sample report (no email/API)
  python run.py --rerender      # rebuild the DRAFT from the live data (no flyer re-fetch)
  python run.py --publish       # promote the current draft → live web root

Review-before-publish: a normal run only produces a DRAFT. After you eyeball it,
run with --publish to push it live.

--notify is what the weekly timer uses (docs/deploy.md §7): an unattended run
that renders in silence is a run you forget to publish. It only sends mail —
replying to it does nothing, and it never publishes.

--rerender re-runs the templates over the already-published report.json — for
shipping UI/template tweaks without re-fetching ads or spending vision tokens.
The deals are reused verbatim; the events section is rebuilt (see
refresh_events), because a re-render that republishes last month's Roxy lineup
looks exactly like a publish where nothing happened.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from settings import load_config
from schema import WeeklyReport

HERE = Path(__file__).resolve().parent


def monday_of_this_week() -> str:
    today = date.today()
    return (today - timedelta(days=today.weekday())).isoformat()


def refresh_events(report: WeeklyReport, cfg: dict, week_of: str, *,
                   live: bool) -> None:
    """Rebuild the report's events section in place from the enabled sources.

    Shared by the full run and --rerender so the two can't drift apart. Every
    source is a public feed (the Roxy adds a few hundred tokens of AI tagging),
    so refreshing on every render is cheap — and a lineup three weeks stale is
    worse than no lineup at all. That's the one place --rerender touches the
    network for events: the flyers and their vision passes stay untouched.

    Sources are switched in config (events.roxy / events.library). Each one is
    additive: a failed fetch keeps whatever that venue had in the report rather
    than blanking the page. ``live=False`` (--sample/--url/--images) leaves the
    events as they are.
    """
    if not live:
        return
    ecfg = cfg.get("events") or {}

    if (ecfg.get("roxy") or {}).get("enabled"):
        try:
            from roxy_fetch import fetch_roxy_events
            from events_enrich import enrich_events
            print("  • The Roxy: fetching this week's lineup…")
            films = fetch_roxy_events(week_of)
            # Assign only once both calls succeed, so a failed fetch keeps
            # whatever lineup the report already had rather than blanking it.
            week_pick = enrich_events(films, week_of)
            _replace_venue(report, "The Roxy Theater", films)
            report.week_pick = week_pick
            print(f"    → {len(films)} film(s) this week")
        except Exception as e:                 # events are additive, never fatal
            print(f"  ! Roxy events fetch failed ({e}) — skipping", file=sys.stderr)
    else:
        # Switched off: drop any lineup (and its AI blurb) carried over in an
        # older report.json, or --rerender would keep republishing it.
        _replace_venue(report, "The Roxy Theater", [])
        report.week_pick = ""

    lib = ecfg.get("library") or {}
    if lib.get("enabled"):
        try:
            from library_fetch import fetch_library_events, VENUE, FEED
            print("  • Missoula Public Library: fetching this week's programs…")
            programs = fetch_library_events(week_of, lib.get("feed") or FEED)
            _replace_venue(report, VENUE, programs)
            print(f"    → {len(programs)} program(s) this week")
        except Exception as e:                 # events are additive, never fatal
            print(f"  ! Library events fetch failed ({e}) — skipping", file=sys.stderr)

    # Retired 2026-11-05: Draught Works' weekly lineup moved to /regulars/.
    # Clear its generated events out of any older report.json.
    _replace_venue(report, "Draught Works Brewery", [])


def _replace_venue(report: WeeklyReport, venue: str, events: list) -> None:
    """Swap one venue's events, keeping every other venue's in place."""
    report.events = [e for e in (report.events or []) if e.venue != venue] + events


def refresh_ymca(cfg: dict, *, live: bool) -> dict | None:
    """The YMCA schedule for /ymca/, or None to leave the existing page alone.

    A plain PDF download plus text parsing — no AI — so like the events it's
    refreshed on every render. On failure the previous page stays up (render
    only rewrites /ymca/ when it gets data), since a slightly old schedule
    beats a missing tab.
    """
    if not live or not (cfg.get("ymca") or {}).get("enabled"):
        return None
    try:
        from ymca_fetch import fetch_ymca_schedule
        print("  • YMCA: fetching the schedule…")
        ymca = fetch_ymca_schedule(cfg)
        n = sum(len(s["items"]) for d in ymca["days"] for s in d["sections"])
        print(f"    → {n} item(s) over {len(ymca['days'])} day(s)")
        return ymca
    except Exception as e:                     # additive, never fatal
        print(f"  ! YMCA schedule fetch failed ({e}) — keeping the old page",
              file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="What's Up Missoula weekly job")
    ap.add_argument("--sample", action="store_true", help="render bundled sample, no network")
    ap.add_argument("--publish", action="store_true", help="promote draft to live")
    ap.add_argument("--rerender", action="store_true",
                    help="rebuild draft from live report.json (reuses the deals, "
                         "refreshes events)")
    ap.add_argument("--url", help="render a single web flyer URL (testing)")
    ap.add_argument("--images", help="analyze flyer image(s)/PDF(s) from a file or folder")
    ap.add_argument("--store", default=None,
                    help="store name for --url, or default store for --images")
    ap.add_argument("--notify", action="store_true",
                    help="email REVIEW_NOTIFY_EMAIL that the draft is ready")
    args = ap.parse_args()

    cfg = load_config()
    from render import render  # imported here so --help works without Jinja2

    draft_dir = HERE / cfg["site"]["draft_dir"] / "current"
    live_dir = (HERE / cfg["site"]["output_dir"]).resolve()

    if args.publish:
        from publish import promote
        # Open price history: record the reviewed week, then export the public
        # copies into the draft so promote() carries them live as /data/.
        # A failure here must not block the publish — the DB is additive.
        draft_report = draft_dir / "report.json"
        if draft_report.exists():
            try:
                import pricedb
                from render import _base_url
                db_path = HERE / "state" / "prices.sqlite"
                rep = WeeklyReport.from_dict(json.loads(draft_report.read_text(encoding="utf-8")))
                n_s, n_d = pricedb.record(db_path, rep)
                pricedb.export(db_path, draft_dir / "data", base_url=_base_url())
                print(f"Price history: recorded {n_d} deal(s) from {n_s} store(s) "
                      f"for week_of {rep.week_of}; exported /data/")
            except Exception as e:  # noqa: BLE001
                print(f"  ! price history not updated: {e}", file=sys.stderr)
        out = promote(draft_dir, live_dir)
        print(f"Published draft → {out}")
        return 0

    # Re-render the templates over already-published data — no email fetch and no
    # vision pass. For shipping UI/template changes without touching the deals.
    if args.rerender:
        src = live_dir / "report.json"
        if not src.exists():
            src = draft_dir / "report.json"   # fall back to the last draft
        if not src.exists():
            print("No report.json to re-render — run a full job first.", file=sys.stderr)
            return 1
        report = WeeklyReport.from_dict(json.loads(src.read_text(encoding="utf-8")))
        # The events section is rebuilt, not carried over: the Roxy lineup turns
        # over weekly, and re-rendering used to republish whatever films were
        # fetched the last time a full run happened. Deals keep the week they
        # were extracted for, so events are fetched for that same week — the
        # page header, the deals, and the lineup all agree.
        if report.week_of != monday_of_this_week():
            print(f"  ! report.json is for week_of {report.week_of}, not this "
                  f"week ({monday_of_this_week()}) — re-rendering it as-is; "
                  f"run a full job to refresh the deals.", file=sys.stderr)
        refresh_events(report, cfg, report.week_of, live=True)
        path = render(report, draft_dir, ymca=refresh_ymca(cfg, live=True))
        print(f"Re-rendered {src} → {path}")
        print("Review it, then run:  python run.py --publish")
        return 0

    week_of = monday_of_this_week()

    # Manual drop folder: PDFs/images hand-uploaded for stores with no scrapeable
    # ad (e.g. Albertsons). Merged into the default weekly run, then archived.
    drops_dir = (HERE / cfg["site"].get("drops_dir", "../drops")).resolve()
    drops_archive = drops_dir / "_archive"
    drop_files: list[Path] = []

    if args.sample:
        report = WeeklyReport.from_dict(json.loads((HERE / "sample_report.json").read_text()))
    elif args.url:
        from web_flyer import render_flyer
        from analyze import analyze
        print(f"Rendering web flyer: {args.url}")
        flyers = render_flyer(args.url, args.store or "Flyer")
        print(f"  → {len(flyers)} image tile(s); analyzing with AI…")
        report = analyze(flyers, week_of, cfg)
    elif args.images:
        from extract import gather_flyer_files, to_flyer_images_pairs
        from analyze import analyze
        pairs = gather_flyer_files(args.images, args.store)
        if not pairs:
            print(f"No image/PDF flyers found at {args.images}", file=sys.stderr)
            return 1
        stores = sorted({h for _, h in pairs})
        print(f"Found {len(pairs)} flyer file(s) across {len(stores)} store(s): {', '.join(stores)}")
        flyers = to_flyer_images_pairs(pairs, cfg)
        print(f"  → {len(flyers)} image tile(s); analyzing with AI…")
        report = analyze(flyers, week_of, cfg)
    else:
        # Default weekly path: fetch flyer emails → render each linked ad → analyze.
        # Two stores are special-cased and don't go through the emailed-flyer loop:
        #   • CHEF'STORE — emails a link to a SPA whose biweekly specials page has
        #     structured JSON; we parse it directly (chefstore_fetch), email-gated.
        #   • web_pdf stores (Rosauers, Good Food Store) — the ad is a PDF on a
        #     public page; we scrape + render it through the vision path every
        #     run, regardless of email (web_pdf_fetch).
        from email_fetch import fetch_flyer_emails
        from web_flyer import render_flyer
        from analyze import analyze

        web_pdf_stores = [s for s in cfg.get("stores", []) if s.get("kind") == "web_pdf"]
        web_pdf_names = {s["name"] for s in web_pdf_stores}
        # Stores whose ad is a web-hosted image flyer (ShopHero SSR page) — no
        # email, scraped every run like web_pdf. See web_ad_fetch.py.
        web_ad_stores = [s for s in cfg.get("stores", []) if s.get("kind") == "web_ad"]
        web_ad_names = {s["name"] for s in web_ad_stores}
        # Stores whose ad lives on Flipp, the circular network (Albertsons) —
        # public backend keyed by zip, no email. See flipp_fetch.py.
        flipp_stores = [s for s in cfg.get("stores", []) if s.get("kind") == "flipp"]
        flipp_names = {s["name"] for s in flipp_stores}

        emails = fetch_flyer_emails(cfg)
        print(f"Found {len(emails)} flyer email(s).")
        chefstore_emails = [e for e in emails if e.store == "CHEF'STORE"]
        flyer_emails = [e for e in emails if e.store != "CHEF'STORE"
                        and e.store not in web_pdf_names and e.store not in web_ad_names
                        and e.store not in flipp_names]

        flyers = []
        for fe in flyer_emails:
            if not fe.flyer_url:
                print(f"  ! {fe.store}: no flyer link found in email — skipping", file=sys.stderr)
                continue
            print(f"  • {fe.store}: rendering {fe.flyer_url[:70]}…")
            try:
                flyers += render_flyer(fe.flyer_url, fe.store)
            except Exception as e:                 # one blocked store shouldn't sink the run
                print(f"  ! {fe.store}: render failed ({e}) — skipping", file=sys.stderr)

        # Web-PDF stores (Rosauers, Good Food Store): fetched every run,
        # independent of email.
        if web_pdf_stores:
            from web_pdf_fetch import fetch_web_pdf_flyers
            for s in web_pdf_stores:
                print(f"  • {s['name']}: fetching web-PDF weekly ad…")
                try:
                    flyers += fetch_web_pdf_flyers(s, cfg)
                except Exception as e:             # a down site shouldn't sink the run
                    print(f"  ! {s['name']}: web-PDF fetch failed ({e}) — skipping", file=sys.stderr)

        # Web-ad stores (Orange Street Food Farm): ShopHero image flyer scraped
        # every run, independent of email.
        if web_ad_stores:
            from web_ad_fetch import fetch_web_ad_flyers
            for s in web_ad_stores:
                print(f"  • {s['name']}: fetching web-ad weekly flyer…")
                try:
                    flyers += fetch_web_ad_flyers(s, cfg)
                except Exception as e:             # a down site shouldn't sink the run
                    print(f"  ! {s['name']}: web-ad fetch failed ({e}) — skipping", file=sys.stderr)

        # Flipp stores (Albertsons): the ad's page images are rebuilt from
        # Flipp's tile CDN every run, independent of email.
        if flipp_stores:
            from flipp_fetch import fetch_flipp_flyers
            for s in flipp_stores:
                print(f"  • {s['name']}: fetching Flipp weekly ad…")
                try:
                    flyers += fetch_flipp_flyers(s, cfg)
                except Exception as e:             # a down CDN shouldn't sink the run
                    print(f"  ! {s['name']}: Flipp fetch failed ({e}) — skipping",
                          file=sys.stderr)

        # Manual drops (any store with no feed): files placed in drops/<Store>/ are
        # merged into this run; subfolder name is the store hint. Skip anything
        # already moved under the _archive subfolder.
        if drops_dir.exists():
            from extract import gather_flyer_files, to_flyer_images_pairs
            drop_pairs = [(p, h) for p, h in gather_flyer_files(drops_dir)
                          if drops_archive not in p.parents]
            if drop_pairs:
                ds = sorted({h for _, h in drop_pairs})
                print(f"  • manual drops: {len(drop_pairs)} file(s) → {', '.join(ds)}")
                flyers += to_flyer_images_pairs(drop_pairs, cfg)
                drop_files = [p for p, _ in drop_pairs]

        if flyers:
            print(f"  → {len(flyers)} image tile(s); analyzing with AI…")
            report = analyze(flyers, week_of, cfg)
        elif chefstore_emails:
            # Only ChefStore arrived this week — start with an empty report
            # and let the structured fetch below populate it.
            report = WeeklyReport(week_of=week_of)
        else:
            print("Could not render any flyer this week — nothing to do.", file=sys.stderr)
            return 1

        # Append CHEF'STORE structured deals (bulk/wholesale, excluded from
        # top_steals by design — household scale vs. case packs aren't a fair
        # comparison).
        if chefstore_emails:
            from chefstore_fetch import fetch_chefstore_deals
            cs_cfg = next((s for s in cfg.get("stores", []) if s.get("name") == "CHEF'STORE"), {})
            store_id = cs_cfg.get("store_id", 505)
            print(f"  • CHEF'STORE: fetching biweekly specials (store #{store_id})…")
            try:
                report.stores.append(fetch_chefstore_deals(store_id=store_id))
            except Exception as e:
                print(f"  ! CHEF'STORE fetch failed ({e}) — skipping", file=sys.stderr)

    # Events page: this week's local lineup (Wed→Wed). The Roxy is fetched from
    # its API and AI-tagged, so it's skipped on the offline/test paths.
    refresh_events(report, cfg, week_of,
                   live=not (args.sample or args.url or args.images))

    path = render(report, draft_dir, ymca=refresh_ymca(
        cfg, live=not (args.sample or args.url or args.images)))
    print(f"Draft rendered → {path}")
    if drop_files:
        from extract import archive_drops
        archive_drops(drop_files, drops_archive, week_of)
        print(f"Archived {len(drop_files)} manual drop file(s) → {drops_archive}")
    # Scheduled runs render unattended, so tell someone the draft is waiting.
    # Deliberately last: a notify failure can't cost us a good draft.
    if args.notify:
        from notify import notify_draft_ready
        notify_draft_ready(report, draft_dir, cfg)
    print("Review it, then run:  python run.py --publish")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
