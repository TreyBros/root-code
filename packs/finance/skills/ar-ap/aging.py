#!/usr/bin/env python3
"""Accounts receivable / payable aging from an invoices CSV. Stdlib only.

    aging.py invoices.csv [--side receivable|payable] [--asof 2026-11-30]

CSV columns (any order): invoice/customer/vendor, issue_date, due_date, amount,
paid_date or status (paid/open). Buckets open invoices by days past due,
ranks the chase list, and computes DSO.
"""
import csv
import sys
from collections import defaultdict
from datetime import date, datetime

TODAY = date.today()


def rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            yield {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}


def pick(cols, *needles):
    """First column matching the first needle, then the second, etc. (needle priority, not column order)."""
    for n in needles:
        c = next((c for c in cols if n in c), None)
        if c:
            return c
    return None


def pdate(s):
    s = str(s).strip(" '\"")
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def pamt(v):
    v = str(v).replace("$", "").replace(",", "")
    try:
        return float(v)
    except ValueError:
        return 0.0


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    opts = {x.split("=")[0].lstrip("-"): (x.split("=")[1] if "=" in x else True) for x in sys.argv[1:] if x.startswith("--")}
    if not a:
        raise SystemExit(__doc__)
    side = str(opts.get("side", "receivable"))
    asof = pdate(str(opts["asof"])) if opts.get("asof") else TODAY
    data = list(rows(a[0]))
    if not data:
        raise SystemExit("Error: empty CSV.")
    cols = list(data[0])
    who = pick(cols, "customer", "client", "vendor", "supplier", "invoice", "name")
    due = pick(cols, "due", "expire")
    issue = pick(cols, "issue", "invoice_date", "date")
    amt = pick(cols, "amount", "total", "value")
    paid = pick(cols, "paid", "closed", "settled")
    status = pick(cols, "status", "state")
    if not all([who, due, amt]):
        raise SystemExit(f"Error: need customer/vendor, due_date and amount columns. Saw: {', '.join(cols)}")

    buckets = [("current", -10**9, 0), ("1-30 days late", 1, 30), ("31-60 days late", 31, 60),
               ("61-90 days late", 61, 90), ("90+ days late", 91, 10**9)]
    open_inv, revenue_days = [], []
    for r in data:
        amt_v = pamt(r.get(amt, ""))
        if not amt_v or not r.get(who):
            continue
        d = pdate(r.get(due, ""))
        if not d:
            continue
        is_paid = (paid and r.get(paid)) or (status and r.get(status, "").lower() in ("paid", "closed", "settled"))
        issued = pdate(r.get(issue, "")) if issue else None
        if issued and not is_paid:
            revenue_days.append((issued, amt_v))
        if is_paid:
            continue
        late = (asof - d).days
        bucket = next(name for name, lo, hi in buckets if lo <= late <= hi)
        open_inv.append((r[who], amt_v, late, bucket, r.get("invoice", "")))

    def lateness(days):
        return f"{days}d late" if days > 0 else f"due in {-days}d"

    if not open_inv:
        print(f"nothing open as of {asof} — everything in the file is paid.")
        return
    total = sum(i[1] for i in open_inv)
    print(f"open {side} as of {asof}: {total:,.2f} across {len(open_inv)} invoices\n")
    print(f"{'bucket':<16}{'amount':>13}{'share':>8}{'count':>7}")
    for name, lo, hi in buckets:
        rows_b = [i for i in open_inv if i[3] == name]
        if rows_b:
            v = sum(i[1] for i in rows_b)
            print(f"{name:<16}{v:>13,.2f}{v / total * 100:>7.1f}%{len(rows_b):>7}")
    if buckets[0][0] not in {i[3] for i in open_inv}:
        print(f"{'current':<16}{'—':>13}{'—':>8}{'—':>7}   (nothing current: every open invoice is late)")

    print(f"\nthe chase list (top 5, {'pay these' if side == 'payable' else 'collect these'} in this order):")
    for who_, v, late, _, inv in sorted(open_inv, key=lambda i: (-i[1], -i[2]))[:5]:
        print(f"  {who_:<26}{v:>12,.2f}  {lateness(late):>12}  {inv}")

    by_who = defaultdict(float)
    for who_, v, *_ in open_inv:
        by_who[who_] += v
    top, top_v = max(by_who.items(), key=lambda kv: kv[1])
    if top_v > total / 3:
        print(f"\nconcentration risk: {top} holds {top_v / total * 100:.0f}% of open {side} ({top_v:,.0f})")

    if revenue_days and len(revenue_days) >= 2:
        span = (max(d for d, _ in revenue_days) - min(d for d, _ in revenue_days)).days
        rev_total = sum(v for _, v in revenue_days)
        if span > 0:
            dso = sum(v * (asof - d).days for d, v in revenue_days) / rev_total
            print(f"rough DSO from this file: {dso:.0f} days (revenue {rev_total:,.0f} over {span} days)")


if __name__ == "__main__":
    main()
