#!/usr/bin/env python3
"""Validate a beancount-format ledger and print a trial balance, P&L or balance sheet.

Stdlib only. Supports the common subset: open/close, balance assertions,
transactions with `*` (cleared) or `!` (pending), tags, quoted payee/narration,
`;` comments, and single-commodity postings (no cost/price tracking).

    ledger.py books.beancount --check
    ledger.py books.beancount --trial
    ledger.py books.beancount --pnl --from 2026-01-01 --to 2026-12-31
    ledger.py books.beancount --balance-sheet --at 2026-12-31
"""
import datetime as dt
import re
import sys
from collections import defaultdict

DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\s+(.*)$")
POSTING = re.compile(r"^\s+([A-Z][A-Za-z0-9:\-]+)\s+(-?[\d,]+\.?\d*)\s+([A-Z]{3,5}|[A-Z0-9]{2,10})\s*(?:;.*)?$")
ERRORS = []


def parse(path):
    """Return (opens, txns, balances, assertions)."""
    opens, txns, balances, assertions = {}, [], defaultdict(lambda: defaultdict(float)), []
    cur = None                                   # transaction being read
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f, 1):
            line = raw.split(";")[0].rstrip()
            if not line.strip():
                continue
            d = DATE.match(line)
            if d:
                y, m, day, rest = d.groups()
                date = dt.date(int(y), int(m), int(day))
                kind, *args = rest.split(None, 1)
                body = args[0] if args else ""
                if kind in ("open", "close"):
                    acct = body.split(";")[0].strip()
                    opens[acct] = (kind, date, ln)
                    cur = None
                elif kind == "balance":
                    parts = body.split(";")[0].split()
                    if len(parts) in (2, 3):
                        acct = parts[0]
                        amt = "".join(parts[1:3])          # "16300.00 USD" or "16300.00USD"
                        ccy = amt[-3:] if amt[-3:].isalpha() else "?"
                        try:
                            val = float(amt[:-3] if ccy.isalpha() else amt)
                        except ValueError:
                            ERRORS.append((ln, f"cannot read balance assertion: {body}"))
                            val, ccy = 0.0, "?"
                        cur = ("balance", date, acct, val, ccy, ln)
                        assertions.append((date, acct, val, ccy, ln))
                    else:
                        ERRORS.append((ln, f"balance directive needs an account and amount: {body}"))
                elif kind in ("*", "!", "txn"):
                    cur = ("txn", date, body, ln, [])
                    txns.append(cur)
                elif kind in ("pad", "price", "event", "custom", "query", "note", "document"):
                    cur = None                        # accepted and ignored
                else:
                    ERRORS.append((ln, f"unknown directive {kind!r}"))
            elif POSTING.match(line) and cur:
                acct, amt, ccy = POSTING.match(line).groups()
                cur[4].append((acct, float(amt.replace(",", "")), ccy, ln))
            elif line.strip().startswith(("commodity", "option", "plugin", "include", "account")):
                continue
            elif cur and re.match(r"^\s+\S", line):
                ERRORS.append((ln, f"cannot parse posting: {line.strip()!r}"))
    return opens, txns, balances, assertions


def check(opens, txns, assertions, balances):
    """Every transaction sums to zero per commodity; balance assertions hold at their date."""
    for txn in txns:
        if len(txn[4]) < 2:
            ERRORS.append((txn[3], "transaction has fewer than two postings"))
            continue
        sums = defaultdict(float)
        for acct, amt, ccy, ln in txn[4]:
            sums[ccy] += amt
        for ccy, total in sums.items():
            if abs(total) > 0.005:
                ERRORS.append((txn[3], f"does not balance: {ccy} legs sum to {total:+.2f} not 0.00"
                                       f"  ({txn[2][:60]})"))
    # running balances per account, in date order
    for txn in txns:
        for acct, amt, ccy, ln in txn[4]:
            balances[(acct, txn[1])][ccy] += amt
    # balance assertions: the account's balance at that date (after same-day txns) must equal it
    for date, acct, want, ccy, ln in assertions:
        have = sum(v.get(ccy, 0.0) for (a, d), v in balances.items() if a == acct and d <= date)
        if abs(have - want) > 0.005:
            ERRORS.append((ln, f"balance assertion failed: {acct} was {have:,.2f} {ccy}, asserted {want:,.2f} {ccy}"))


def balances_at(balances, day):
    out = defaultdict(lambda: defaultdict(float))
    for (acct, d), ccys in balances.items():
        if d <= day:
            for c, v in ccys.items():
                out[acct][c] += v
    return out


def trial(accounts, bal):
    print(f"{'account':<44}{'balance':>14}")
    for acct in sorted(bal):
        for ccy, v in sorted(bal[acct].items()):
            if abs(v) > 0.0001:
                print(f"{acct:<44}{v:>12,.2f} {ccy}")


def pnl(bal):
    inc = {a: v for a, v in bal.items() if a.startswith("Income:")}
    exp = {a: v for a, v in bal.items() if a.startswith("Expenses:")}
    def total(d):
        return sum(sum(x.values()) for x in d.values())
    ti, te = -total(inc), total(exp)
    print(f"{'income':<44}")
    for a in sorted(inc):
        for ccy, v in sorted(inc[a].items()):
            if abs(-v) > 0.0001:
                print(f"  {a:<42}{-v:>12,.2f} {ccy}")
    print(f"{'expenses':<44}")
    for a in sorted(exp):
        for ccy, v in sorted(exp[a].items()):
            if abs(v) > 0.0001:
                print(f"  {a:<42}{v:>12,.2f} {ccy}")
    print(f"{'NET INCOME':<44}{ti - te:>12,.2f}")
    if ti:
        print(f"  gross income {ti:,.2f}  expenses {te:,.2f}  margin {(ti - te) / ti * 100:.1f}%")


def balance_sheet(bal):
    def sect(prefix):
        rows = {a: v for a, v in bal.items() if a.startswith(prefix)}
        t = sum(sum(x.values()) for x in rows.values())
        return rows, t
    assets, ta = sect("Assets:")
    liabs, tl = sect("Liabilities:")              # ledger-negative; owed amounts
    equity, te = sect("Equity:")                  # ledger-negative
    profit = -sum(sum(x.values()) for a, x in bal.items() if a.startswith("Income:")) \
             - sum(sum(x.values()) for a, x in bal.items() if a.startswith("Expenses:"))
    for title, rows in (("ASSETS", assets), ("LIABILITIES", liabs), ("EQUITY", equity)):
        print(title)
        for a in sorted(rows):
            for ccy, v in sorted(rows[a].items()):
                if abs(v) > 0.0001:
                    print(f"  {a:<42}{abs(v):>12,.2f} {ccy}" + ("" if v > 0 else "  (credit balance)"))
    print(f"  {'net income to date':<40}{profit:>12,.2f}")
    print(f"{'TOTALS':<44}{ta:>12,.2f} assets | {abs(tl):>12,.2f} liabilities | {abs(te):>12,.2f} equity")
    print(f"  identity: assets {ta:,.2f} = liabilities {abs(tl):,.2f} + equity {abs(te):,.2f} + profit {profit:,.2f}"
          f"   residual {ta - abs(tl) - abs(te) - profit:,.2f} (want 0.00)")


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
    opts, pos = _opts(sys.argv[1:])
    a = [x for x in pos]
    if not a:
        raise SystemExit(__doc__)
    opens, txns, balances, assertions = parse(a[0])
    check(opens, txns, assertions, balances)
    if ERRORS:
        print(f"LEDGER HAS {len(ERRORS)} ERROR(S):")
        for ln, msg in ERRORS[:20]:
            print(f"  line {ln}: {msg}")
        if len(ERRORS) > 20:
            print(f"  ... {len(ERRORS) - 20} more")
        sys.exit(1)
    print(f"ledger ok: {len(txns)} transactions, {len(opens)} accounts")
    today = dt.date.today()
    if opts.get("trial"):
        trial(opens, balances_at(balances, today))
    if opts.get("pnl"):
        lo = dt.date.fromisoformat(opts["from"]) if opts.get("from") else dt.date(today.year, 1, 1)
        hi = dt.date.fromisoformat(opts["to"]) if opts.get("to") else today
        day_bal = defaultdict(lambda: defaultdict(float))
        for (acct, d), ccys in balances.items():
            if lo <= d <= hi:
                for c, v in ccys.items():
                    day_bal[acct][c] += v
        print(f"\np&l {lo} .. {hi}")
        pnl(day_bal)
    if opts.get("balance-sheet"):
        at = dt.date.fromisoformat(opts["at"]) if opts.get("at") else today
        print(f"\nbalance sheet at {at}")
        balance_sheet(balances_at(balances, at))


if __name__ == "__main__":
    main()
