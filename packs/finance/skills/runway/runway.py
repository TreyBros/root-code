#!/usr/bin/env python3
"""Cash burn and runway from a bank/ledger CSV export. Stdlib only.

    runway.py cash.csv --cash 184000 [--months 6]

CSV: date, description, amount (sign conventions auto-detected: spending
negative or positive both work). --cash is the current cash balance; without
it, the ending balance from the CSV is used.
"""
import csv
import statistics
import sys
from collections import defaultdict
from datetime import datetime, date

INCOME_WORDS = ("direct dep", "deposit", "invoice", "payment received", "payment for invoice",
                "stripe payout", "wire in", "ach credit", "revenue", "sales", "customer payment")


def rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            yield {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}


def pick(cols, *needles):
    return next((c for c in cols if any(n in c for n in needles)), None)


def pdate(s):
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s.strip(" '\""), fmt)
        except ValueError:
            pass
    return None


def pamt(v):
    v = str(v).replace("$", "").replace(",", "").strip("()'\"")
    return float(v) if v else 0.0


def _opts(argv):
    """--flag value (space form) and --flag=value both work; bare --flag is True.
    Returns (opts, positionals) with flag values excluded from the positionals."""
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


def main():
    opts, a = _opts(sys.argv[1:])
    if not a:
        raise SystemExit(__doc__)
    data = list(rows(a[0]))
    cols = list(data[0])
    dcol, mcol, acol = pick(cols, "date", "posted"), pick(cols, "description", "merchant", "name", "payee", "detail"), pick(cols, "amount", "value")
    if not all([dcol, mcol, acol]):
        raise SystemExit(f"Error: need date/description/amount columns. Saw: {', '.join(cols)}")
    txs = []
    for r in data:
        d, m = pdate(r.get(dcol, "")), r.get(mcol, "")
        if d and m:
            txs.append((d, m, pamt(r.get(acol, ""))))
    if not txs:
        raise SystemExit("Error: no usable rows.")
    # Two export conventions: bank-style (spending negative, income positive) and
    # card-style (charges positive). Decide from income rows; with none of those,
    # from which sign dominates the real (non-zero) amounts.
    nonzero = [(m, v) for _, m, v in txs if abs(v) > 0.005]
    bank_style = any(v > 0 and any(w in m.lower() for w in INCOME_WORDS) for m, v in nonzero) \
                 or (not any(any(w in m.lower() for w in INCOME_WORDS) for m, v in nonzero)
                     and sum(v < 0 for _, v in nonzero) > len(nonzero) / 2)
    txs = [(d, m, -v if bank_style else v) for d, m, v in txs]     # normalize: spending positive

    if opts.get("months"):
        from datetime import timedelta
        cutoff = max(d for d, _, _ in txs) - timedelta(days=int(opts["months"]) * 30.44)
        txs = [t for t in txs if t[0] >= cutoff]

    months = sorted({(d.year, d.month) for d, _, _ in txs})
    span = len(months) or 1
    inflow = sum(-v for _, m, v in txs if v < 0)
    outflow = sum(v for _, _, v in txs if v > 0)
    net = inflow - outflow
    net_m = net / span
    cash = float(opts["cash"]) if opts.get("cash") else inflow - outflow    # fallback: net movement
    # monthly net series for trend
    per_month = defaultdict(float)
    for d, m, v in txs:
        per_month[(d.year, d.month)] += -v              # month net: money in minus money out
    series = [per_month[k] for k in months]
    burn_m = -statistics.fmean(series)          # positive when burning
    trend = (statistics.fmean(series[-3:]) - statistics.fmean(series[:3])) / 3 if len(series) >= 6 else None
    stdev = statistics.stdev(series) if len(series) >= 3 else 0.0

    print(f"period {min(d for d, _, _ in txs):%Y-%m} .. {max(d for d, _, _ in txs):%Y-%m}  ({span} months)")
    print(f"money in   {inflow / span:,.0f}/mo    money out {outflow / span:,.0f}/mo")
    print(f"net {'burn' if net < 0 else 'surplus'}: {abs(net_m):,.0f}/mo" if net else "net: 0 — breakeven")
    if len(series) >= 6:
        print(f"burn trend: {trend:+,.0f}/mo²  (monthly net changing by that much each month)")
    print(f"month-to-month variability: ±{stdev:,.0f}")
    if burn_m > 0 and cash > 0:
        m = cash / burn_m
        print(f"cash {cash:,.0f} / burn {burn_m:,.0f}/mo -> runway {m:.1f} months")
        from datetime import timedelta
        print(f"cash runs out about {(date.today() + timedelta(days=m * 30.44)):%B %Y}")
        target = 18
        if m < target:
            print(f"to reach {target} months: cut monthly burn by {burn_m - cash / target:,.0f}"
                  f" (to {cash / target:,.0f}/mo) or raise {burn_m * (target - m):,.0f}")
    elif net >= 0:
        print(f"cash positive flow: breakeven or profitable over this period — no runway clock running")
    else:
        print(f"cash {cash:,.0f} with net inflow — no runway concern from these numbers")
    outs = defaultdict(float)
    for d, m, v in txs:
        if v > 0:
            outs[m[:24]] += v
    print("\nbiggest outflows:")
    for name, v in sorted(outs.items(), key=lambda kv: -kv[1])[:3]:
        print(f"  {name:<26}{v / span:>10,.0f}/mo")


if __name__ == "__main__":
    main()
