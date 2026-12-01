#!/usr/bin/env python3
"""Funnel conversion audit. Stdlib only.

    funnel.py funnel.csv [--value 120] [--stage-col stage --count-col users]
    funnel.py --stages "visits=12000,signups=900,activated=400,paid=120" [--value 120]

CSV: two columns, stage name and count, in funnel order. --value is what one
final conversion is worth: the report then prices every leak.
"""
import csv
import sys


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


def num(v):
    return float(str(v).replace(",", "").strip(" '\"$%") or 0)


def pick(cols, *needles):
    return next((c for c in cols if any(n in c for n in needles)), None)


def stages_from(opts, pos):
    if opts.get("stages"):
        return [(k.strip(), num(v)) for k, _, v in (p.partition("=") for p in str(opts["stages"]).split(","))
                if k.strip()]
    if not pos:
        return []
    with open(pos[0], newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        cols = [(c or "").strip().lower() for c in reader.fieldnames or []]
        scol = pick(cols, "stage", "step", "event", "name")
        ccol = pick(cols, "count", "users", "value", "total", "number")
        if not scol or not ccol:
            # no header names that match: take the first two columns
            f.seek(0)
            return [(r[0].strip(), num(r[1])) for r in csv.reader(f) if len(r) > 1 and num(r[1])]
        rows = [{(k or "").strip().lower(): v for k, v in r.items()} for r in reader]
    return [(r[scol], num(r[ccol])) for r in rows if r.get(scol)]


def main():
    opts, pos = _opts(sys.argv[1:])
    stages = stages_from(opts, pos)
    if len(stages) < 2:
        print(__doc__.strip())
        return 1
    value = num(opts["value"]) if opts.get("value") else None
    print(f"{'stage':<16}{'count':>10}{'step':>9}{'of top':>9}{'lost':>10}")
    top = stages[0][1]
    drops = []
    for i, (name, count) in enumerate(stages):
        step = count / stages[i - 1][1] if i and stages[i - 1][1] else 1.0
        overall = count / top if top else 0.0
        lost = stages[i - 1][1] - count if i else 0
        print(f"{name[:15]:<16}{count:>10,.0f}{step:>8.1%}{overall:>9.1%}{lost:>10,.0f}")
        if i:
            drops.append((name, step, lost))
    worst = min(drops, key=lambda d: d[1])
    best = max(drops, key=lambda d: d[1])
    print(f"\nbiggest leak: {stages[drops.index(worst)][0]} → {worst[0]} at {worst[1]:.1%} "
          f"({worst[2]:,.0f} lost)")
    print(f"healthiest step: → {best[0]} at {best[1]:.1%}")
    overall = stages[-1][1] / top if top else 0
    print(f"top to bottom: {overall:.2%}")
    if value and worst[2]:
        print(f"at {value:,.0f} per final conversion: that leak costs about "
              f"{worst[2] * overall * value:,.0f} per cohort")
        if worst[1] < best[1]:
            fixed = worst[2] * best[1]
            print(f"lifting it to the best step's {best[1]:.1%} adds about "
                  f"{fixed - worst[2] * worst[1]:,.0f} more conversions "
                  f"({(fixed - worst[2] * worst[1]) * overall * value:,.0f} in value)")
    print("\nA leak is a hypothesis, not a diagnosis: check tracking first, then a sample of users.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
