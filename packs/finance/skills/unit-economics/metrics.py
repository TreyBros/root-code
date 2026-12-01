#!/usr/bin/env python3
"""Subscription/SaaS unit economics from a monthly metrics CSV. Stdlib only.

    metrics.py metrics.csv

CSV columns (any order, extras ignored): month, mrr, customers, new_customers,
cac, gross_profit. Derives MRR growth, churn, LTV, LTV:CAC, payback, gross
margin, Rule of 40.
"""
import csv
import statistics
import sys


def rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            yield {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}


def pick(cols, *needles):
    return next((c for c in cols if any(n in c for n in needles)), None)


def num(v):
    v = str(v).replace("$", "").replace(",", "").replace("%", "")
    try:
        return float(v)
    except ValueError:
        return None


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        raise SystemExit(__doc__)
    data = list(rows(a[0]))
    if not data:
        raise SystemExit("Error: empty CSV.")
    cols = list(data[0])
    mrr_c, cust_c, new_c, cac_c, gp_c = (pick(cols, "mrr", "revenue"), pick(cols, "customers", "subs"),
                                         pick(cols, "new"), pick(cols, "cac", "acquisition"),
                                         pick(cols, "gross_profit", "gross"))
    if not mrr_c:
        raise SystemExit(f"Error: need an mrr (or revenue) column. Saw: {', '.join(cols)}")
    mrr = [num(r[mrr_c]) for r in data]
    mrr = [m for m in mrr if m is not None]
    if len(mrr) < 2:
        raise SystemExit("Error: need at least two months of MRR.")
    n = len(mrr)
    growth = (mrr[-1] / mrr[0]) ** (1 / (n - 1)) - 1
    mom = [b / a - 1 for a, b in zip(mrr, mrr[1:])]

    customers = [num(r[cust_c]) for r in data if cust_c] if cust_c else []
    customers = [c for c in customers if c is not None]
    churn = None
    if len(customers) >= 2:
        # implied: customers_lost / customers, from consecutive months minus new
        losses = []
        for i in range(1, len(customers)):
            prev, now = customers[i - 1], customers[i]
            new = num(data[i].get(new_c, "")) if new_c else None
            lost = prev + (new or 0) - now
            if prev > 0 and lost >= 0:
                losses.append(lost / prev)
        if losses:
            churn = statistics.fmean(losses)

    arpu = mrr[-1] / customers[-1] if customers and customers[-1] else None
    ltv = (arpu / churn) if (arpu and churn) else None
    cac = num(data[-1].get(cac_c, "")) if cac_c else None
    gp = num(data[-1].get(gp_c, "")) if gp_c else None
    margin = gp / mrr[-1] if (gp is not None and mrr[-1]) else None

    print(f"mrr {mrr[-1]:,.0f} across {n} months   latest growth {mom[-1] * 100:+.1f}%/mo   "
          f"compound {growth * 100:+.1f}%/mo (doubling every {0.6931 / growth:.0f} months if steady)"
          if growth > 0 else f"mrr {mrr[-1]:,.0f} across {n} months — shrinking {growth * 100:+.1f}%/mo")
    if customers:
        print(f"customers {customers[-1]:,.0f}" + (f"   ARPU ${arpu:,.2f}/mo" if arpu else ""))
    if churn is not None:
        print(f"implied churn {churn * 100:.1f}%/mo   -> lose the whole base in about {1 / churn:.0f} months")
    if ltv and cac:
        ratio = ltv / cac
        payback = cac / (arpu * (margin if margin else 1)) if arpu else None
        print(f"ltv ${ltv:,.0f} / cac ${cac:,.0f} = {ratio:.1f}:1"
              + ("" if ratio >= 3 else "   <- below the ~3:1 convention: acquisition leaks money")
              + (f"   cac payback {payback:.1f} months" if payback else ""))
    elif cac:
        print(f"cac ${cac:,.0f} (no churn data to derive LTV — pass new_customers and customer counts)")
    if margin is not None:
        growth_annual = growth * 100 * 12
        r40 = growth_annual + margin * 100
        print(f"gross margin {margin * 100:.0f}%   rule of 40: {growth_annual:.0f} + {margin * 100:.0f} = {r40:.0f}"
              f"  ({'passing' if r40 >= 40 else 'below'} 40)")
    if len(mom) >= 6:
        early, late = mom[:3], mom[-3:]
        if statistics.fmean(late) < statistics.fmean(early) * 0.5 and statistics.fmean(early) > 0:
            print("note: growth is decelerating (first months grew faster than the last three)")


if __name__ == "__main__":
    main()
