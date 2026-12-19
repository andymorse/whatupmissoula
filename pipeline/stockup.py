"""Stock-up finder: which freezer-friendly bulk buys hit their target price.

Reads the owner's list (site/data/stockup.yaml), checks a week's deals against
it with plain keyword rules (no AI: same answer every time, no cost), and adds
price history from the price DB (pipeline/state/prices.sqlite) as it builds up.

This is the engine for the planned stock-up / meal-prep page. That page stays
unpublished (stockup.yaml `published: false`) until there are ~6-8 weeks of
history; until then, run this to see what it would say:

    python stockup.py                    # this week's draft
    python stockup.py --live             # what's published right now
    python stockup.py path/to/report.json --db path/to/prices.sqlite

Only $/lb deals are compared. Case packs (CHEF'STORE) and "each" prices are
left out on purpose, so a $19.99 case can never look like a $19.99/lb steal.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
STOCKUP = HERE.parent / "site" / "data" / "stockup.yaml"
DB = HERE / "state" / "prices.sqlite"


@dataclass
class Rule:
    name: str
    match: list[str]
    target: float
    all: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    freezer_months: float | None = None

    def _rx(self, term: str) -> re.Pattern:
        # Whole words, case-insensitive, optional plural: "drumstick" matches
        # "Drumsticks"; "ham" never matches "hamburger" or "Hamilton".
        words = r"\s+".join(re.escape(w) for w in term.lower().split())
        return re.compile(rf"\b{words}(?:s|es)?\b", re.I)

    def matches(self, item: str) -> bool:
        return (any(self._rx(t).search(item) for t in self.match)
                and all(self._rx(t).search(item) for t in self.all)
                and not any(self._rx(t).search(item) for t in self.exclude))


def load_rules(path: Path = STOCKUP) -> tuple[list[Rule], bool]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rules = [Rule(name=i["name"], match=i["match"], target=float(i["target"]),
                  all=i.get("all") or [], exclude=i.get("exclude") or [],
                  freezer_months=i.get("freezer_months"))
             for i in doc.get("items") or []]
    return rules, bool(doc.get("published"))


def _per_lb(unit, unit_price, sale_price):
    if unit != "$/lb":
        return None
    return unit_price if unit_price is not None else sale_price


def history(rule: Rule, db_path: Path, before_week: str) -> dict:
    """Best $/lb per earlier week for this rule, from the price DB."""
    if not db_path.is_file():
        return {"weeks": 0, "low": None, "low_week": None}
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        best: dict[str, float] = {}
        for week, item, unit, up, sp in con.execute(
                "SELECT week_of, item, unit, unit_price, sale_price FROM deal_history"
                " WHERE week_of < ?", (before_week,)):
            p = _per_lb(unit, up, sp)
            if p and rule.matches(item):
                best[week] = min(p, best.get(week, p))
    finally:
        con.close()
    if not best:
        return {"weeks": 0, "low": None, "low_week": None}
    low_week = min(best, key=best.get)
    return {"weeks": len(best), "low": best[low_week], "low_week": low_week}


def find(report: dict, rules: list[Rule], db_path: Path = DB) -> list[dict]:
    """One entry per rule: its matching deals (cheapest first) and history."""
    out = []
    for rule in rules:
        hits = []
        for s in report.get("stores", []):
            if not s.get("in_scope", True):
                continue
            for d in s.get("deals", []):
                p = _per_lb(d.get("unit"), d.get("unit_price"), d.get("sale_price"))
                if p and rule.matches(d["item"]):
                    hits.append({"store": s["name"], "item": d["item"], "per_lb": p,
                                 "valid_through": s.get("valid_through"),
                                 "at_target": p <= rule.target})
        hits.sort(key=lambda h: h["per_lb"])
        hist = history(rule, db_path, report["week_of"])
        best = hits[0]["per_lb"] if hits else None
        out.append({
            "name": rule.name, "target": rule.target,
            "freezer_months": rule.freezer_months, "deals": hits,
            "stock_up": bool(hits and hits[0]["at_target"]),
            "history": hist,
            "lowest_seen": bool(best is not None and hist["low"] is not None
                                and best <= hist["low"]),
        })
    return out


def email_lines(report: dict, db_path: Path = DB) -> list[str]:
    """Stock-up section for the Wednesday review email (notify.py)."""
    rules, _ = load_rules()
    results = find(report, rules, db_path)
    hits = [r for r in results if r["stock_up"]]
    near = [r for r in results if r["deals"] and not r["stock_up"]]
    if not hits and not near:
        return []
    lines = [f"Stock-up buys ({len(hits)} at or under your target $/lb)"]
    for r in hits:
        d, h = r["deals"][0], r["history"]
        note = ""
        if r["lowest_seen"]:
            note = f"  <-- LOWEST in {h['weeks'] + 1} weeks tracked"
        elif h["weeks"]:
            note = f"  (low so far ${h['low']:.2f}, {h['low_week']})"
        lines.append(f"  - {r['name']}: ${d['per_lb']:.2f}/lb @ {d['store']}"
                     f" (target ${r['target']:.2f}){note}")
    if near:
        lines.append("  Also on sale, above target: " + "; ".join(
            f"{r['name']} ${r['deals'][0]['per_lb']:.2f}" for r in near))
    lines.append("  (targets: site/data/stockup.yaml)")
    return lines + [""]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", nargs="?", help="report.json (default: current draft)")
    ap.add_argument("--live", action="store_true", help="use the published report.json")
    ap.add_argument("--db", default=str(DB), help="price DB for history")
    args = ap.parse_args()

    if args.report:
        src = Path(args.report)
    elif args.live:
        src = HERE.parent / "site" / "output" / "report.json"
    else:
        src = HERE / "drafts" / "current" / "report.json"
    report = json.loads(src.read_text(encoding="utf-8"))
    rules, published = load_rules()

    results = find(report, rules, Path(args.db))
    print(f"Stock-up check for week of {report['week_of']}  "
          f"(page {'LIVE' if published else 'not published yet'})\n")
    for r in sorted(results, key=lambda r: (not r["stock_up"], r["name"])):
        flag = "STOCK UP" if r["stock_up"] else ("on sale " if r["deals"] else "-       ")
        h = r["history"]
        hist = (f"  [{h['weeks']} wk history, low ${h['low']:.2f} on {h['low_week']}"
                f"{'; LOWEST SEEN' if r['lowest_seen'] else ''}]" if h["weeks"] else "")
        print(f"{flag}  {r['name']:<28} target ${r['target']:.2f}/lb{hist}")
        for d in r["deals"][:3]:
            mark = "*" if d["at_target"] else " "
            print(f"      {mark} ${d['per_lb']:.2f}/lb  {d['store'][:22]:<22} {d['item'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
