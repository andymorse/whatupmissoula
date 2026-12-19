# Open data: Missoula grocery price history

What's Up Missoula keeps every published week of grocery ad deals in a public
database. The goal is the "Project PIG" idea (judge a deal by real price
history, not the store's "was" price) done in the open: anyone can grab the
data, whether that's a person with a spreadsheet, a researcher, or another app
such as [Cocoa](cocoa-integration.md).

## API

The site has a read-only JSON API at `/api/v1/`: this week's deals, top steals,
stores, per-store price history, weeks, and events. It's documented for people
at `/api/` (linked in the footer), for tools at `/api/v1/openapi.json`, and for
AI agents at `/llms.txt`. It's made of static files rebuilt on each publish by
`pipeline/api.py`, so there's no app server. Contract: fields are only added
under `/api/v1/`; anything breaking goes to `/api/v2/`.

## Bulk files (on the live site)

| URL | What | Use it for |
|---|---|---|
| `/data/index.json` | Manifest: license, schema version, last update, week range, stores, file URLs | Check this first; poll `updated_at` to see when new data is in |
| `/data/prices.sqlite` | The full database (SQLite) | Real queries, apps |
| `/data/deals.csv` | The `deal_history` view, flattened | Spreadsheets, quick analysis |
| `/report.json` | This week's full report (deals + top steals + events) | "What's on sale right now" |

All of these, plus `/api/v1/*` and `/llms.txt`, are served with `Access-Control-Allow-Origin: *`, so browser apps can
fetch them directly. No key, no account, no rate-limit theater; please cache
(the data changes once a week, normally Wednesday).

## Schema (version 1)

- **`ad_weeks`**: one row per store per published week. `week_of` (ISO Monday
  the site used), `store` (display name, including location for multi-store
  chains), `store_kind`, `valid_from` / `valid_through` (from the ad),
  `published_at`. Unique on `(week_of, store)`.
- **`deals`**: one row per advertised item, `ad_week_id` → `ad_weeks.id`.
  `item` (ad wording), `category`, `sale_price`, `regular_price`, `unit`
  (`$/lb`, `$/oz`, …), `unit_price`, `requires_loyalty` (0/1), `caveats` (JSON
  array), `confidence` (`high`/`medium`/`low`), `note`, `pick` (`editor` =
  ★ Editor's Pick, `wum` = WUM Pick, else NULL), `product_key`.
- **`deal_history`** (view): the two joined. This is what the CSV contains.
- **`meta`**: `schema_version`, `updated_at`.

Categories: `produce, meat_seafood, dairy_eggs, bakery, pantry, frozen,
beverages, snacks, household, other`.

## Caveats (read these)

- **Advertised prices only.** These are mostly sale prices from weekly ads, not
  everyday shelf prices. They show what a good sale looks like at a store. They
  don't show what you'd pay any day of the week.
- **AI-extracted, human-reviewed.** An AI reads the ads, and the site owner
  reviews each week before it publishes. Mistakes still slip through, so use
  `confidence`.
- **`regular_price` is the store's claim**, not something we verified.
- **`product_key` is NULL for now.** It's reserved for normalized product
  matching (phase 1 below). Until then, matching the same product across weeks
  or stores means fuzzy-matching `item`.
- History starts from the first publish after this shipped (December 2026).
  Earlier weeks weren't kept.

## How it's built

`pipeline/pricedb.py`. On `run.py --publish` the reviewed draft's deals are
recorded into `pipeline/state/prices.sqlite` (persistent volume, the canonical
copy), then exported to `/data/` and promoted with the rest of the site.
Recording is idempotent per `(week_of, store)`, so republishing a week replaces
it rather than duplicating it.

The SQL is deliberately Postgres-portable (TEXT/REAL/INTEGER, ISO date strings,
0/1 booleans, JSON-as-text, no SQLite-only features). When it's time to move to
Postgres, load the same tables and keep exporting the SQLite + CSV snapshots, so
consumers don't have to change anything.

## Roadmap for the data

0. **Collect** (shipped): every published week saved.
1. **Normalize**: AI emits brand, size and a `product_key` at extraction, plus a
   `products` table confirmed once per product. This is the hard part.
2. **Use it on the site** (after about 8–12 weeks of data): "lowest in N weeks"
   badges, and Top Steals judged against history instead of the store's claim.
3. **Product pages**: price trends per product, cross-store unit-price
   comparison, stock-up alerts.
4. **Personal layer**: lives in Cocoa, not WUM (see `cocoa-integration.md`).
