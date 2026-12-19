# Handoff note for the Cocoa project

**To:** the Claude Code session working on Cocoa
**From:** the What's Up Missoula (WUM) project, 2026-12-19
**Status:** proposal; nothing built on the Cocoa side yet.

## The idea

WUM is building a public, open history of Missoula grocery ad prices (see
[open-data.md](open-data.md)). It's based on a Reddit post called "Project PIG"
(Purchasing Intelligence Gateway): use price history plus your own receipts to
tell whether a deal is actually good, then build a personal weekly shopping
report.

The work is split by privacy:

| Lives in WUM (public, no accounts) | Lives in Cocoa (personal, private) |
|---|---|
| Weekly ad deals for every Missoula store | The household's own purchases: Monarch Money transactions, itemized receipts (Costco, Walmart, Amazon, Target via Retail Sync) |
| Price history per store and item | What *we* actually paid, and how often we buy it |
| Product normalization (`product_key`, planned) | Household preferences and habits, watchlist |
| "Is this a good sale?" for everyone | "Should *we* stock up?" and the personalized weekly shopping report / list |

WUM never receives personal data. Cocoa only *reads* from WUM.

## How Cocoa connects (no auth, no API to call)

1. `GET https://<WUM_DOMAIN>/data/index.json` returns the manifest. Compare
   `updated_at` with the last sync, and stop if nothing changed. New data
   normally lands Wednesdays.
2. `GET /data/prices.sqlite` (full DB) or `/data/deals.csv` (flat). Pull the
   whole thing each time. It's small, and that avoids building a sync protocol.
3. Optionally `GET /report.json` for the current week's deals, the top steals,
   and the week's `valid_from`/`valid_through`.

CORS is open (`Access-Control-Allow-Origin: *`), so this works from a browser
app as well as a server. Pin `schema_version` from the manifest. If it goes up,
check `open-data.md` for the new schema before trusting the data.

## Suggested build in Cocoa

1. **WUM sync**: fetch and cache as above, on a weekly schedule or on open.
2. **Receipts DB**: itemized purchases from Monarch (via its MCP/API) and
   receipts. Keep it Cocoa's own store and independent of Monarch, like the
   PIG post says.
3. **Product matching**: map receipt line items to WUM items. Use WUM's
   `product_key` once it ships; until then, fuzzy match on name + size + unit
   and keep a confirmed-mapping table so each match is only researched once.
   If Cocoa builds a good normalizer first, offer it back to WUM so both sides
   share one product key.
4. **Weekly personal report**: this week's WUM deals × things we buy × our own
   price history, flagged when a deal beats what we normally pay. Add stock-up
   alerts for unusual lows, and a by-store shopping list.
5. **Trends**: per-product spend and price over time.

## Security: treat WUM data as untrusted input

WUM's text fields (`item`, `note`, `caveats`) come from an AI reading store
ads, which are content from outside. Cocoa should:

- **Never let it act as instructions.** If Cocoa feeds WUM rows to an AI, pass
  them as quoted data, not as part of the prompt. Don't give that step any
  tools that touch Monarch or other personal data based on the text alone.
- **Open the SQLite file defensively:** read-only (`mode=ro` URI),
  `PRAGMA trusted_schema=OFF`, and pull only the plain tables/columns you need.
  Or use the CSV.
- **Escape on display.** Never render WUM strings as HTML.
- **Keep the direction one-way.** Cocoa downloads from WUM and sends nothing
  back, so no personal data ever leaves Cocoa.

## Things to know

- WUM prices are **advertised** (mostly sale) prices, AI-extracted then
  human-reviewed. Receipts are the ground truth for what was actually paid, and
  are the only source of everyday shelf prices.
- Store names include the location for multi-location chains (Missoula locals
  care which store). Don't strip it.
- Costco isn't in WUM (no usable ad source). Receipts are Cocoa's only Costco
  data.
- WUM history starts December 2026, so "good price" logic will be thin for the
  first couple of months.
