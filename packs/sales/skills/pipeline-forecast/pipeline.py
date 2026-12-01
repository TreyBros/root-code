#!/usr/bin/env python3
"""Pipeline and forecast from a deals CSV. Stdlib only.

    pipeline.py deals.csv [--quota 400000] [--asof 2026-03-01] [--stale 30]

Columns matched by name: deal/account, stage, amount, probability, close date,
owner/rep, last activity. Without a probability column, stage names are mapped to
standard weights (and the mapping is printed, so it can be argued with).
"""
import csv
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

STAGE_WEIGHTS = (("closed won", 1.0), ("won", 1.0), ("verbal", 0.9), ("contract", 0.85),
                 ("negotiat", 0.7), ("proposal", 0.5), ("quote", 0.5), ("demo", 0.35),
                 ("evaluat", 0.3), ("discovery", 0.2), ("qualif", 0.15), ("prospect", 0.1),
                 ("lead", 0.05))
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
    v = str(v).replace(",", "").strip(" '\"$€£%")
    try:
        return float(v or 0)
    except ValueError:
        return 0.0


def pdate(v):
    v = str(v).strip()
    for fmt in DATE_FMTS:
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    return None


def weight(stage, have_probability):
    if have_probability:
        return None
    low = stage.lower()
    return next((w for key, w in STAGE_WEIGHTS if key in low), 0.1)


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    rows = list(csv.DictReader(open(pos[0], newline="", encoding="utf-8-sig", errors="replace")))
    if not rows:
        print(f"{pos[0]}: no rows")
        return 1
    rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in rows]
    cols = list(rows[0])
    c = {"deal": pick(cols, "deal", "account", "opportunit", "name", "company"),
         "stage": pick(cols, "stage", "status", "phase"),
         "amount": pick(cols, "amount", "value", "arr", "mrr", "acv", "size", "total"),
         "probability": pick(cols, "probability", "prob", "confidence", "%"),
         "close": pick(cols, "close", "expected", "target date", "decision"),
         "owner": pick(cols, "owner", "rep", "salesperson", "ae"),
         "activity": pick(cols, "last activity", "last touch", "activity", "updated", "modified")}
    for need in ("stage", "amount"):
        if not c[need]:
            print(f"need a {need} column; saw: {', '.join(cols)}")
            return 1
    asof = pdate(opts["asof"]) if opts.get("asof") else date.today()
    stale_days = int(opts.get("stale") or 30)
    quota = num(opts["quota"]) if opts.get("quota") else None
    have_prob = bool(c["probability"])

    deals = []
    for r in rows:
        stage = r.get(c["stage"], "")
        prob = num(r.get(c["probability"])) if have_prob else None
        if prob is not None and prob > 1:
            prob /= 100
        w = prob if prob is not None else weight(stage, have_prob) * (
            1 if stage.lower() not in ("closed lost", "lost") else 0)
        close = pdate(r.get(c["close"], "")) if c["close"] else None
        act = pdate(r.get(c["activity"], "")) if c["activity"] else None
        deals.append({"name": r.get(c["deal"]) if c["deal"] else "?",
                      "stage": stage or "?", "amount": num(r.get(c["amount"], 0)), "prob": w,
                      "close": close, "owner": (r.get(c["owner"]) if c["owner"] else "") or "—",
                      "act": act, "lost": "lost" in stage.lower()})

    live = [d for d in deals if not d["lost"]]
    total = sum(d["amount"] for d in live)
    weighted = sum(d["amount"] * d["prob"] for d in live)
    print(f"{len(live)} open deals · pipeline {total:,.0f} · weighted forecast {weighted:,.0f}"
          + (f" · as of {asof}" if asof else ""))
    if have_prob:
        print("weights: the probability column in the file")
    else:
        print("weights: " + ", ".join(f"{k} {v:.0%}" for k, v in STAGE_WEIGHTS[:7])
              + " ... (add a probability column to override)")
    if quota:
        gap = quota - weighted
        print(f"quota {quota:,.0f} · coverage {weighted / quota:.2f}x · "
              + (f"gap {gap:,.0f}" if gap > 0 else f"{abs(gap):,.0f} over"))
        if weighted < quota and total:
            print(f"to close the gap at current win rates you need about "
                  f"{gap / (weighted / total):,.0f} more qualified pipeline")

    by_stage = defaultdict(lambda: [0, 0.0, 0.0])
    for d in live:
        s = by_stage[d["stage"]]
        s[0] += 1
        s[1] += d["amount"]
        s[2] += d["amount"] * d["prob"]
    print(f"\n{'stage':<18}{'deals':>6}{'value':>12}{'weighted':>12}")
    for stage, (n, val, wv) in sorted(by_stage.items(), key=lambda kv: -kv[1][2]):
        print(f"{stage[:17]:<18}{n:>6}{val:>12,.0f}{wv:>12,.0f}")

    slipped = [d for d in live if d["close"] and d["close"] < asof]
    if slipped:
        print(f"\nslipped ({len(slipped)} deals, close date before today): {sum(d['amount'] for d in slipped):,.0f} "
              f"· weighted {sum(d['amount'] * d['prob'] for d in slipped):,.0f}")
        for d in sorted(slipped, key=lambda d: -d["amount"])[:5]:
            print(f"  {d['name'][:28]:<30}{d['amount']:>10,.0f}  due {d['close']}  {d['owner']}")
        print("  a slipped deal still marked open is usually a no: ask for one dated next step or move it")
    if c["activity"]:
        stale = [d for d in live if d["act"] and (asof - d["act"]).days > stale_days]
        if stale:
            print(f"\nno activity in {stale_days}+ days ({len(stale)}, {sum(d['amount'] for d in stale):,.0f}): "
                  + ", ".join(d["name"][:20] for d in sorted(stale, key=lambda d: -d["amount"])[:6]))
        unknown = [d for d in live if not d["act"]]
        if unknown:
            print(f"no activity date at all: {len(unknown)} deals — they cannot be forecast")
    if live:
        top = max(live, key=lambda d: d["amount"])
        if total and top["amount"] / total > 0.25:
            print(f"\nconcentration: {top['name']} is {top['amount'] / total:.0%} of the pipeline "
                  f"({top['amount']:,.0f}). One slip is a bad quarter.")
    horizon = [d for d in live if d["close"] and asof <= d["close"] <= asof + timedelta(days=92)]
    if horizon:
        print(f"\nnext 90 days: {sum(d['amount'] for d in horizon):,.0f} open, "
              f"{sum(d['amount'] * d['prob'] for d in horizon):,.0f} weighted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
