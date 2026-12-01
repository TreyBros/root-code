#!/usr/bin/env python3
"""Vendor and subscription spend from a CSV. Stdlib only.

    spend.py vendors.csv [--headcount 40] [--days 90] [--asof 2026-12-01]

Columns matched by name: vendor, amount, cycle (monthly/annual/quarterly),
renewal date, owner, category, seats. Annualises everything, then finds the
duplicates, the renewals coming up and the categories worth renegotiating.
"""
import csv
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

PER_YEAR = {"month": 12, "monthly": 12, "mo": 12, "year": 1, "annual": 1, "annually": 1, "yr": 1,
            "quarter": 4, "quarterly": 4, "qtr": 4, "week": 52, "weekly": 52, "day": 365, "daily": 365}
DATE_FMTS = ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m/%d/%y", "%Y/%m/%d", "%b %d %Y", "%d %b %Y")


def _opts(argv):
    """--flag value (space form) and --flag=value both work; bare --flag is True."""
    out, pos, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            if "=" in a:
                out[a.split("=")[0].lstrip("-")] = a.split("=", 1)[1]
            elif i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                out[a.lstrip("-")] = argv[i + 1]
                i += 1
            else:
                out[a.lstrip("-")] = True
        else:
            pos.append(a)
        i += 1
    return out, pos


def pick(cols, *needles):
    return next((c for c in cols if any(n in c for n in needles)), None)


def num(v):
    v = str(v).replace(",", "").strip(" '\"$€£")
    try:
        return float(v or 0)
    except ValueError:
        return 0.0


def pdate(v):
    for fmt in DATE_FMTS:
        try:
            return datetime.strptime(str(v).strip(), fmt).date()
        except ValueError:
            pass
    return None


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(open(pos[0], newline="", encoding="utf-8-sig", errors="replace"))]
    if not rows:
        print(f"{pos[0]}: no rows")
        return 1
    cols = list(rows[0])
    c = {"vendor": pick(cols, "vendor", "supplier", "tool", "service", "merchant", "name"),
         "amount": pick(cols, "amount", "cost", "price", "total", "monthly"),
         "cycle": pick(cols, "cycle", "billing", "frequency", "period", "interval"),
         "renewal": pick(cols, "renewal", "next charge", "renews", "date", "due"),
         "owner": pick(cols, "owner", "admin", "team", "department"),
         "category": pick(cols, "category", "type", "group"),
         "seats": pick(cols, "seat", "user", "licence", "license", "quantity", "qty")}
    if not c["vendor"] or not c["amount"]:
        print(f"need a vendor and an amount column; saw: {', '.join(cols)}")
        return 1
    asof = pdate(opts["asof"]) if opts.get("asof") else date.today()
    window = int(opts.get("days") or 90)

    book = []
    for r in rows:
        cycle = (r.get(c["cycle"], "") if c["cycle"] else "monthly").lower()
        per_year = next((v for k, v in PER_YEAR.items() if k in cycle), 12)
        amount = num(r.get(c["amount"], 0))
        book.append({"vendor": r.get(c["vendor"]) or "?",
                     "amount": amount, "year": amount * per_year, "cycle": cycle,
                     "renewal": pdate(r.get(c["renewal"], "")) if c["renewal"] else None,
                     "owner": (r.get(c["owner"]) if c["owner"] else "") or "—",
                     "category": (r.get(c["category"]) if c["category"] else "") or "uncategorised",
                     "seats": num(r.get(c["seats"], 0)) if c["seats"] else None})
    annual = sum(b["year"] for b in book)
    print(f"{len(book)} vendors · {annual:,.0f}/year · {annual / 12:,.0f}/month")
    head = num(opts["headcount"]) if opts.get("headcount") else None
    if head:
        print(f"per head: {annual / head:,.0f}/year over {head:.0f} people")

    cats = defaultdict(float)
    for b in book:
        cats[b["category"]] += b["year"]
    print("\nby category")
    for name, value in sorted(cats.items(), key=lambda kv: -kv[1]):
        print(f"  {name[:30]:<32}{value:>12,.0f}/yr  {value / annual:>5.1%}")

    print("\nbiggest lines")
    for b in sorted(book, key=lambda b: -b["year"])[:10]:
        short = next((k for k in ("monthly", "annual", "quarter", "week", "day") if k in b["cycle"]),
                     b["cycle"])[:7]
        print(f"  {b['vendor'][:28]:<30}{b['amount']:>10,.0f}/{short:<8}"
              f"{b['year']:>11,.0f}/yr  {b['owner'][:12]}")

    dupes = {k: [b for b in book if b["category"] == k] for k in cats if k != "uncategorised"}
    overlap = {k: v for k, v in dupes.items() if len(v) > 1}
    if overlap:
        print("\ntwo or more vendors in one category — consolidation candidates")
        for k, v in sorted(overlap.items(), key=lambda kv: -sum(b["year"] for b in kv[1])):
            print(f"  {k[:24]:<26}{sum(b['year'] for b in v):>10,.0f}/yr  "
                  + ", ".join(f"{b['vendor']}({b['year']:,.0f})" for b in v))

    soon = sorted([b for b in book if b["renewal"] and asof <= b["renewal"] <= asof + timedelta(days=window)],
                  key=lambda b: b["renewal"])
    if soon:
        print(f"\nrenewing in {window} days: {sum(b['year'] for b in soon):,.0f}/yr at stake")
        for b in soon:
            print(f"  {b['renewal']}  {(b['renewal'] - asof).days:>3}d  {b['vendor'][:26]:<28}"
                  f"{b['year']:>10,.0f}/yr  {b['owner']}")
    else:
        print(f"\nno renewals in the next {window} days on file"
              + ("" if c["renewal"] else " (no renewal column: add one)"))
    if c["seats"]:
        poor = [b for b in book if b["seats"] and b["year"] / b["seats"] > 400]
        if poor:
            print("\nover ~400/seat/year — check usage before renewing: "
                  + ", ".join(b["vendor"][:20] for b in poor[:6]))
    print("\nAnnualising everything is the first cut; the second is asking each owner what they still use.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
