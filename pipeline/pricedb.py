"""Open price-history database: every published week's deals, kept forever.

Why: the weekly report.json is overwritten each run, so until this existed the
site had no memory. Price history is what turns "$2.99" into "lowest Yoke's
price in 12 weeks" — and every week not recorded is a week we can't get back.

Design rules (see docs/open-data.md):
  * Only PUBLISHED weeks go in — run.py calls record() from --publish, so the
    open data is the human-reviewed data, never an unreviewed draft.
  * record() is idempotent per (week_of, store): republishing a week (e.g. after
    --rerender) replaces that store-week's rows instead of duplicating them.
  * Postgres-portable SQL: TEXT/REAL/INTEGER, ISO-8601 date strings, booleans
    as 0/1, list fields as JSON text. No SQLite-only features, so the upgrade
    path is a dump + load, not a rewrite.
  * The canonical file lives in pipeline/state/ (a persistent volume); export()
    writes public copies (SQLite + CSV + manifest) into the site's /data/.
"""
from __future__ import annotations

import csv
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from schema import WeeklyReport

SCHEMA_VERSION = 1

# Bump SCHEMA_VERSION and add a migration step when changing these.
DDL = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- One row per store per published ad week.
CREATE TABLE IF NOT EXISTS ad_weeks (
    id             INTEGER PRIMARY KEY,
    week_of        TEXT NOT NULL,          -- ISO Monday the site published it under
    store          TEXT NOT NULL,          -- as shown on the site, incl. location
    store_kind     TEXT,                   -- e.g. 'bulk_wholesale' (CHEF'STORE)
    valid_from     TEXT,                   -- ISO date, from the ad
    valid_through  TEXT,                   -- ISO date, from the ad
    published_at   TEXT NOT NULL,          -- ISO-8601 UTC timestamp
    UNIQUE (week_of, store)
);

-- One row per advertised item.
CREATE TABLE IF NOT EXISTS deals (
    id               INTEGER PRIMARY KEY,
    ad_week_id       INTEGER NOT NULL REFERENCES ad_weeks(id) ON DELETE CASCADE,
    item             TEXT NOT NULL,        -- as written in the ad (AI-extracted)
    category         TEXT,
    sale_price       REAL,
    regular_price    REAL,                 -- the store's own "was" price, if stated
    unit             TEXT,                 -- e.g. '$/lb', '$/oz', '$/dozen'
    unit_price       REAL,
    requires_loyalty INTEGER NOT NULL DEFAULT 0,
    caveats          TEXT,                 -- JSON array of strings
    confidence       TEXT,                 -- extraction confidence: high/medium/low
    note             TEXT,
    pick             TEXT,                 -- 'editor' (Editor's Pick) | 'wum' (WUM Pick) | NULL
    product_key      TEXT                  -- normalized product id (phase 1; NULL for now)
);

CREATE INDEX IF NOT EXISTS deals_ad_week ON deals (ad_week_id);
CREATE INDEX IF NOT EXISTS deals_product ON deals (product_key);
CREATE INDEX IF NOT EXISTS ad_weeks_store ON ad_weeks (store, week_of);
"""

# Flat view: what most people want ("every price, with its store and dates").
VIEW = """
CREATE VIEW IF NOT EXISTS deal_history AS
SELECT w.week_of, w.store, w.store_kind, w.valid_from, w.valid_through,
       d.item, d.category, d.sale_price, d.regular_price, d.unit, d.unit_price,
       d.requires_loyalty, d.caveats, d.confidence, d.note, d.pick, d.product_key
FROM deals d JOIN ad_weeks w ON w.id = d.ad_week_id;
"""

CSV_COLUMNS = ["week_of", "store", "store_kind", "valid_from", "valid_through",
               "item", "category", "sale_price", "regular_price", "unit",
               "unit_price", "requires_loyalty", "caveats", "confidence", "note",
               "pick", "product_key"]


def pick_of(d) -> str | None:
    """Public name for the site's badges: 'editor' = ★ Editor's Pick (the
    owner's own list), 'wum' = WUM Pick (household staples). Never 'ai'."""
    if not getattr(d, "watchlist_hit", False):
        return None
    return "editor" if d.watchlist_source == "mine" else "wum"


def _csv_safe(v):
    """Neutralize spreadsheet formula injection (OWASP): item/note text comes
    from AI-read store ads, and a cell starting with = + - @ would be executed
    by Excel/Sheets. Numbers pass through untouched."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def connect(path: str | Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    # The file is published. Zero deleted rows on disk so a corrected or pulled
    # week can't be recovered from free pages of the public copy. (Some SQLite
    # builds default to this; don't rely on it.)
    con.execute("PRAGMA secure_delete = ON")
    con.executescript(DDL + VIEW)
    con.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)",
                (str(SCHEMA_VERSION),))
    con.commit()
    return con


def record(db_path: str | Path, report: WeeklyReport) -> tuple[int, int]:
    """Upsert every in-scope store-week of ``report``. Returns (stores, deals)."""
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    con = connect(db_path)
    n_stores = n_deals = 0
    try:
        with con:
            for s in report.stores:
                if not s.in_scope or not s.deals:
                    continue
                # Replace, don't duplicate: delete the store-week (cascades to
                # its deals) and insert fresh.
                con.execute("DELETE FROM ad_weeks WHERE week_of = ? AND store = ?",
                            (report.week_of, s.name))
                cur = con.execute(
                    "INSERT INTO ad_weeks (week_of, store, store_kind, valid_from,"
                    " valid_through, published_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (report.week_of, s.name, s.kind, s.valid_from, s.valid_through, now))
                wid = cur.lastrowid
                con.executemany(
                    "INSERT INTO deals (ad_week_id, item, category, sale_price,"
                    " regular_price, unit, unit_price, requires_loyalty, caveats,"
                    " confidence, note, pick) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(wid, d.item, d.category, d.sale_price, d.regular_price, d.unit,
                      d.unit_price, int(bool(d.requires_loyalty)),
                      json.dumps(d.caveats or []), d.confidence, d.note, pick_of(d))
                     for d in s.deals])
                n_stores += 1
                n_deals += len(s.deals)
            con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('updated_at', ?)",
                        (now,))
    finally:
        con.close()
    return n_stores, n_deals


def snapshot(db_path: str | Path, dest: str | Path) -> Path:
    """Write a consistent copy of the DB to ``dest`` for the off-site backup.

    The home box pulls this file (docs/deploy.md §9), so it must never be seen
    half-written: VACUUM INTO a temp file in the same folder, then an atomic
    rename. The DB only changes on publish, so one snapshot per publish is a
    complete backup.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    if tmp.exists():
        tmp.unlink()
    con = connect(db_path)
    try:
        con.execute("VACUUM INTO ?", (str(tmp),))
    finally:
        con.close()
    tmp.replace(dest)
    return dest


def export(db_path: str | Path, out_dir: str | Path, *, base_url: str | None = None,
           license_id: str = "CC-BY-4.0") -> Path:
    """Write the public copies into ``out_dir`` (the site's /data/ folder)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    src = connect(db_path)
    try:
        # VACUUM INTO writes a compacted, consistent copy with no free pages,
        # so nothing deleted from the master DB ships in the public file.
        dst_path = out / "prices.sqlite"
        if dst_path.exists():
            dst_path.unlink()
        src.execute("VACUUM INTO ?", (str(dst_path),))

        rows = src.execute(
            f"SELECT {', '.join(CSV_COLUMNS)} FROM deal_history"
            " ORDER BY week_of, store, item").fetchall()
        with (out / "deals.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(CSV_COLUMNS)
            w.writerows([[_csv_safe(v) for v in r] for r in rows])

        weeks = [r[0] for r in src.execute(
            "SELECT DISTINCT week_of FROM ad_weeks ORDER BY week_of")]
        stores = [r[0] for r in src.execute(
            "SELECT DISTINCT store FROM ad_weeks ORDER BY store")]
        meta = dict(src.execute("SELECT key, value FROM meta").fetchall())
    finally:
        src.close()

    def url(name: str) -> str:
        return f"{base_url}/data/{name}" if base_url else f"/data/{name}"

    manifest = {
        "name": "What's Up Missoula grocery ad price history",
        "description": ("Every deal from Missoula grocery store weekly ads, as "
                        "published on What's Up Missoula, one row per advertised item."),
        "license": license_id,
        "schema_version": int(meta.get("schema_version", SCHEMA_VERSION)),
        "updated_at": meta.get("updated_at"),
        "weeks": {"count": len(weeks), "first": weeks[0] if weeks else None,
                  "last": weeks[-1] if weeks else None},
        "stores": stores,
        "row_count": len(rows),
        "files": {
            "sqlite": url("prices.sqlite"),
            "csv": url("deals.csv"),
            "latest_week": (f"{base_url}/report.json" if base_url else "/report.json"),
        },
        "caveats": [
            "Prices are AI-extracted from store ads, then human-reviewed before publish; "
            "errors are possible — check the 'confidence' column.",
            "These are ADVERTISED prices (mostly sales), not everyday shelf prices.",
            "regular_price is the store's own claimed 'was' price when the ad states one.",
            "product_key is reserved for normalized product matching and is NULL until "
            "that ships.",
        ],
        "docs": "docs/open-data.md in the What's Up Missoula repo",
    }
    (out / "index.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out
