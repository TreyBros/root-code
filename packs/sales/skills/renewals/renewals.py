#!/usr/bin/env python3
"""Renewal risk and expansion from a renewals CSV. Stdlib only.

    renewals.py renewals.csv [--days 90] [--asof 2026-03-01]

Columns matched by name: account, arr/mrr/amount, renewal date, usage change (%),
open tickets, champion (yes/no), notes. Missing columns just reduce the signals,
and the report says which signals it had.
"""
import csv
import sys
from datetime import date, datetime, timedelta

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
    v = str(v).replace(",", "").replace("%", "").strip(" '\"$€£")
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


def yes(v):
    return str(v).strip().lower() in ("y", "yes", "true", "1", "✓", "x")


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
    c = {"account": pick(cols, "account", "customer", "company", "name"),
         "arr": pick(cols, "arr", "mrr", "amount", "value", "contract value"),
         "date": pick(cols, "renewal", "expires", "expiry", "end date", "term end"),
         "usage": pick(cols, "usage", "activity", "adoption"),
         "tickets": pick(cols, "ticket", "support", "cases"),
         "champion": pick(cols, "champion", "sponsor", "contact"),
         "notes": pick(cols, "note", "comment", "reason", "status")}
    if not c["account"] or not c["date"]:
        print(f"need an account and a renewal date column; saw: {', '.join(cols)}")
        return 1
    asof = pdate(opts["asof"]) if opts.get("asof") else date.today()
    window = int(opts.get("days") or 90)

    book = []
    for r in rows:
        when = pdate(r.get(c["date"], ""))
        arr = num(r.get(c["arr"], 0)) if c["arr"] else 0.0
        usage = num(r.get(c["usage"], 0)) if c["usage"] else None
        tickets = num(r.get(c["tickets"], 0)) if c["tickets"] else None
        champion = yes(r.get(c["champion"])) if c["champion"] else None
        notes = (r.get(c["notes"]) if c["notes"] else "").lower()
        risk, why = 0, []
        if usage is not None and usage <= -20:
            risk += 2
            why.append(f"usage {usage:+.0f}%")
        elif usage is not None and usage < 0:
            risk += 1
            why.append(f"usage {usage:+.0f}%")
        if tickets is not None and tickets >= 5:
            risk += 1
            why.append(f"{tickets:.0f} open tickets")
        if champion is False:
            risk += 2
            why.append("no champion")
        if any(w in notes for w in ("downgrade", "cancel", "churn", "budget cut", "not renew", "consolidat")):
            risk += 3
            why.append("notes say " + next(w for w in ("cancel", "downgrade", "churn", "budget cut", "not renew",
                                                        "consolidat") if w in notes))
        if usage is not None and usage >= 25:
            why.append(f"usage {usage:+.0f}%: expansion candidate")
        book.append({"account": r.get(c["account"]) or "?", "arr": arr, "date": when, "risk": risk,
                     "why": why, "usage": usage})
    known = [b for b in book if b["date"]]
    total = sum(b["arr"] for b in known)
    print(f"{len(known)} accounts · {total:,.0f} annual value · as of {asof}")

    soon = sorted([b for b in known if asof <= b["date"] <= asof + timedelta(days=window)],
                  key=lambda b: b["date"])
    at_risk = [b for b in soon if b["risk"] >= 2]
    print(f"\nrenewing in {window} days: {len(soon)} accounts, {sum(b['arr'] for b in soon):,.0f} "
          f"· at risk {sum(b['arr'] for b in at_risk):,.0f} ({len(at_risk)})")
    for b in soon:
        flag = "▲" if b["risk"] >= 2 else "·"
        print(f"  {flag} {b['account'][:26]:<28}{b['arr']:>10,.0f}  {b['date']}  "
              f"{(b['date'] - asof).days:>3}d  " + ", ".join(b["why"]))

    overdue = [b for b in known if b["date"] < asof]
    if overdue:
        print(f"\npast the renewal date and still on the books: {len(overdue)}, "
              f"{sum(b['arr'] for b in overdue):,.0f} — expired contracts are the quietest churn there is")
        for b in sorted(overdue, key=lambda b: -b["arr"])[:5]:
            print(f"  {b['account'][:26]:<28}{b['arr']:>10,.0f}  {b['date']}")

    by_month = {}
    for b in known:
        if b["date"] >= asof:
            by_month[b["date"].strftime("%Y-%m")] = by_month.get(b["date"].strftime("%Y-%m"), 0) + b["arr"]
    if by_month:
        print("\nrenewal value by month: " + " · ".join(f"{m} {v:,.0f}" for m, v in sorted(by_month.items())[:9]))
    if known:
        top = max(known, key=lambda b: b["arr"])
        if total and top["arr"] / total > 0.3:
            print(f"concentration: {top['account']} is {top['arr'] / total:.0%} of renewal value")
    expand = [b for b in known if b["usage"] is not None and b["usage"] >= 25 and b["date"] >= asof]
    if expand:
        print(f"\nexpansion candidates (usage up 25%+): {len(expand)}, {sum(b['arr'] for b in expand):,.0f} "
              f"today — ask for more seats/usage at the renewal, not after it")
    missing = [s for s, col in (("usage change", c["usage"]), ("open tickets", c["tickets"]),
                                ("champion", c["champion"])) if not col]
    if missing:
        print(f"\nnot scored: {', '.join(missing)} — add the column for a sharper risk call")
    return 0


if __name__ == "__main__":
    sys.exit(main())
