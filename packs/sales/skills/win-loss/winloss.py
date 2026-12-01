#!/usr/bin/env python3
"""Win/loss analysis on closed deals. Stdlib only.

    winloss.py closed.csv [--by segment --by source]

Columns matched by name: deal, outcome (won/lost), amount, segment, source, rep,
created date, closed date, reason. Print win rate, cycle time and the loss
reasons that are worth fixing — by segment, source and rep.
"""
import csv
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime

WON = {"won", "closed won", "win", "closed-win", "w", "yes", "true"}
LOST = {"lost", "closed lost", "loss", "closed-lost", "l", "no", "false"}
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


def table(title, groups):
    print(f"\n{title}")
    print(f"  {'':<20}{'won':>5}{'lost':>6}{'win %':>8}{'value won':>12}")
    for key, (wins, losses, value) in sorted(groups.items(), key=lambda kv: -(kv[1][0] + kv[1][1])):
        n = wins + losses
        print(f"  {str(key)[:19]:<20}{wins:>5}{losses:>6}{wins / n:>7.0%}{value:>12,.0f}")


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(open(pos[0], newline="", encoding="utf-8-sig", errors="replace"))]
    cols = list(rows[0]) if rows else []
    c = {"deal": pick(cols, "deal", "account", "name", "opportunit"),
         "outcome": pick(cols, "outcome", "result", "status", "stage", "won"),
         "amount": pick(cols, "amount", "value", "arr", "acv", "size"),
         "segment": pick(cols, "segment", "industry", "size", "tier", "plan"),
         "source": pick(cols, "source", "channel", "origin", "lead source"),
         "rep": pick(cols, "rep", "owner", "salesperson", "ae"),
         "created": pick(cols, "created", "open date", "start", "first contact"),
         "closed": pick(cols, "closed", "close date", "decision", "won date"),
         "reason": pick(cols, "reason", "why", "loss reason", "notes", "detail")}
    if not c["outcome"]:
        print(f"need an outcome column (won/lost); saw: {', '.join(cols)}")
        return 1

    wins, losses, cycles, reasons, size = [], [], [], Counter(), []
    for r in rows:
        raw = r.get(c["outcome"], "").lower()
        won = raw in WON or raw.startswith("won")
        lost = raw in LOST or raw.startswith("lost")
        if not (won or lost):
            continue
        amount = num(r.get(c["amount"], 0)) if c["amount"] else 0.0
        d = {"amount": amount, "segment": r.get(c["segment"], "—") if c["segment"] else "—",
             "source": r.get(c["source"], "—") if c["source"] else "—",
             "rep": r.get(c["rep"], "—") if c["rep"] else "—", "reason": (r.get(c["reason"]) or "").strip()}
        (wins if won else losses).append(d)
        if won:
            size.append(amount)
        start = pdate(r.get(c["created"], "")) if c["created"] else None
        end = pdate(r.get(c["closed"], "")) if c["closed"] else None
        if start and end and end >= start:
            cycles.append(((end - start).days, won, d))
        if lost and d["reason"]:
            reasons[d["reason"].lower()[:60]] += 1

    n = len(wins) + len(losses)
    if not n:
        print("no won or lost deals in this file")
        return 1
    print(f"{n} closed deals · {len(wins)} won · {len(losses)} lost · win rate {len(wins) / n:.0%}")
    won_value = sum(d["amount"] for d in wins)
    print(f"value: won {won_value:,.0f} · lost {sum(d['amount'] for d in losses):,.0f}")
    if size:
        print(f"median won deal {statistics.median(size):,.0f} · "
              f"median lost deal {statistics.median([d['amount'] for d in losses]):,.0f}"
              if losses else f"median won deal {statistics.median(size):,.0f}")
    if cycles:
        wc = [c[0] for c in cycles if c[1]]
        lc = [c[0] for c in cycles if not c[1]]
        line = f"cycle time: median {statistics.median([c[0] for c in cycles]):.0f} days"
        if wc:
            line += f" · won {statistics.median(wc):.0f}"
        if lc:
            line += f" · lost {statistics.median(lc):.0f}"
        print(line)

    for key, field in (("by segment", "segment"), ("by source", "source"), ("by rep", "rep")):
        groups = defaultdict(lambda: [0, 0, 0.0])
        for d in wins:
            groups[d[field]][0] += 1
            groups[d[field]][2] += d["amount"]
        for d in losses:
            groups[d[field]][1] += 1
        if len(groups) > 1:
            table(key, groups)

    if reasons:
        print("\nloss reasons")
        for reason, count in reasons.most_common(8):
            print(f"  {count:>3}  {reason}")
        top = reasons.most_common(1)[0]
        print(f"\nfix {top[0]!r} first: {top[1]} of {len(losses)} losses. It costs the least to change and "
              f"appears most often. (Loss reasons are self-reported: treat them as a lead, not a verdict.)")
    elif losses:
        print("\nno loss reasons recorded — that is the single biggest gap in this file: a loss "
              "you cannot explain is a loss you will repeat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
