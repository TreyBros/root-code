---
name: win-loss
description: Win/loss analysis on closed deals: win rate by segment, source and rep, cycle time, loss reasons worth fixing. Use when asked why deals are lost, what to change in the sales process, or how a segment is performing.
---

Three lost deals are an anecdote. This skill turns a file of them into a decision.

## Step 1 — the numbers

    python3 <skill folder>/winloss.py closed.csv

Columns: deal, outcome (won/lost), amount, segment, source, rep, created date,
closed date, reason. Prints win rate, value won and lost, median deal size, cycle
time won vs lost, then the breakdown by segment, source and rep.

## Step 2 — what the numbers mean

- **Win rate without value won is misleading.** A 40% win rate on small deals and
  0% on enterprise is a business that cannot afford its sales team.
- **Cycle time is a cash number.** A 90-day cycle ties up the cost of selling for
  a quarter; shortening it is worth roughly the same as winning one more deal.
- **Segment differences** are usually qualification differences. Before
  recommending "sell more enterprise", check whether enterprise wins came from
  referral, not from outbound.
- **Loss reasons are self-reported.** Buyers say "no budget" when the value was
  not clear and "chose competitor" when they never understood the difference.
  Group them, then say what each group really points at.

## Step 3 — one change

Pick the single highest-leverage change: qualification criteria, a segment to stop
selling to, or the discovery question that would have surfaced the reason earlier.
Name the metric that tells you whether it worked, and after how many deals you
could know. Never conclude from fewer than ~20 closed deals without saying so.
