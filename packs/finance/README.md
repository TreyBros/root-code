# Root Finance

**What a pack looks like in practice.** The same harness, a business-finance &
accounting distribution. Nothing in the core changed.

The personal-finance edition (budgets, retirement, mortgages) was replaced —
see git history — because the harness is a commodity and the value is in the
curated domain. This pack is curated for running a business's money.

## What's in it

Six skills, each a `SKILL.md` plus a stdlib-only Python tool (no dependencies,
no API keys), and six `/commands`:

| Skill | What it does | Backbone |
|---|---|---|
| `books-keeper` | Double-entry bookkeeping: chart of accounts, transaction entry, validation, trial balance, P&L, balance sheet | **beancount format** (the open-source plain-text accounting standard) |
| `ar-ap` | Receivables/payables aging, chase list in order, DSO, customer concentration | your invoices CSV |
| `runway` | Burn rate, its trend, months of runway, the cut needed for 18 months | your cash CSV |
| `unit-economics` | MRR growth, churn, LTV:CAC, CAC payback, Rule of 40 | your metrics CSV |
| `peer-benchmark` | Compare against public peers' real figures from their 10-K filings: margins, ROE, leverage | SEC XBRL |
| `fx-check` | Currency conversion for invoicing and pricing abroad | ECB rates |

Half of every `SKILL.md` is *how to report honestly* — name your sources, don't
fudge an unbalanced ledger, flag customer concentration, say the hard thing
first. That's the domain intelligence, and it's all in this folder.

## Why beancount

Books live in plain text the agent can read, write and validate; the ledger tool
checks that every transaction sums to zero and prints real statements. Files are
compatible with the wider beancount ecosystem, so nothing is locked in.

## Install

```sh
packs/install.sh finance        # → ~/.rootcode/packs/finance
```

## Try it

```sh
rootcode --pack=finance
/books setup                          # chart of accounts + a starter ledger
/aging invoices.csv
/runway cash.csv --cash 184000
/metrics metrics.csv
/peers MSFT CRM GOOGL --mine 'revenue 4.2M, net income 0.3M'
```

The tools run directly too, from `~/.rootcode/packs/finance/skills/`:

```sh
python3 books-keeper/ledger.py sample-books.beancount --pnl
```

## The theory being tested

The agent harness is a commodity; the moat is curation. This folder is a whole
vertical: same loop, different curated tools and reporting discipline. `packs/marketing`, `packs/sales`, `packs/legal` and `packs/ops` are the
same shape.
