---
name: renewals
description: Renewal risk and expansion from a renewals CSV: days to renewal, risk score, revenue at risk, expired contracts. Use when asked about renewals, churn risk, or expansion this quarter.
---

Renewals are the cheapest revenue and the quietest churn. Work the calendar.

## Step 1 — score the book

    python3 <skill folder>/renewals.py renewals.csv [--days 90] [--asof 2026-12-01]

Columns: account, arr/mrr, renewal date, usage change %, open tickets, champion,
notes. Missing columns just narrow the score, and the report says which signals
were missing.

## Step 2 — say what a risk score is

The score is a prompt, not a prediction. The signals that matter most, in order:

1. **A champion who has left** — nothing else predicts churn like this.
2. **Usage down more than 20%** — they are already leaving, they just have not
   said so.
3. **Notes mentioning budget, downgrade or consolidation** — treat as announced.
4. **Support tickets piling up** — the relationship is being spent.

Then: days to renewal, the notice period (check the contract — a renewal 20 days
out with a 30-day notice clause is already late), and the value at risk.

## Step 3 — the actions

For each high-risk account in the window: one named next step, a date, and who
owns it. For expansion candidates (usage up 25%+): ask at renewal, before the
contract resets, and tie the ask to the usage number.

Expired contracts still on the books are the first thing to raise, every time.
