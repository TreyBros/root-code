---
name: books-keeper
description: Double-entry bookkeeping in beancount format. Set up a chart of accounts, enter transactions, validate a ledger, produce a trial balance. Use when asked to do bookkeeping, record transactions, fix an unbalanced ledger, or set up accounting for a business.
---

Keep the books in beancount format — plain text, double-entry, auditable.
Every transaction balances to zero; that is the whole system.

## Step 1 — read or create the ledger

A ledger is a text file (`.beancount`). Creating one for a business starts with
an `open` directive per account:

```
2024-01-01 open Assets:Bank:Business-Checking
2024-01-01 open Assets:Accounts-Receivable
2024-01-01 open Liabilities:Credit-Card:Amex-Business
2024-01-01 open Income:Sales
2024-01-01 open Expenses:Software:Cloud
2024-01-01 open Equity:Opening-Balances
```

Standard chart of accounts: `Assets` (bank, receivable, fixed), `Liabilities`
(cards, loans, payable), `Equity` (opening balances, owner draws), `Income`
(per revenue stream), `Expenses` (nested by category). Debits increase Assets
and Expenses; credits increase Income, Liabilities and Equity — but in beancount
you just make postings sum to zero and the signs take care of themselves.

Enter a transaction like this (the `*` means cleared; `!` means pending):

```
2026-03-14 * "Figma" "Annual seat renewal"
  Liabilities:Credit-Card:Amex-Business   -180.00 USD
  Expenses:Software:Cloud                  180.00 USD
```

Convention: the posting against cash/credit carries the sign you'd expect from
the bank statement (a purchase is negative on the card), and the offsetting
posting is positive. Income postings are negative (they balance the credit).

## Step 2 — validate and report

Run the ledger tool (in this skill's folder):

    python3 <skill folder>/ledger.py books.beancount --check
    python3 <skill folder>/ledger.py books.beancount --trial
    python3 <skill folder>/ledger.py books.beancount --pnl --from 2026-01-01 --to 2026-03-31
    python3 <skill folder>/ledger.py books.beancount --balance-sheet --at 2026-03-31

It validates every transaction sums to zero, reports the offending entry with
its line number if not, checks `balance` assertions, and prints the requested
statement from the ledger.

## Rules

- When entering transactions from a statement or receipt, always name the file
  or message the figures came from in the narration — future-you audits this.
- If a transaction won't balance, do not fudge an amount to make it pass. Ask
  what the missing leg is (it's usually a fee, a tax line, or owner's equity).
- Never invent balances. If the opening cash balance isn't stated, ask.
- Accruals: invoices owed to the business hit `Assets:Accounts-Receivable`,
  not Income. Income is the revenue event, receivable is the cash event.
