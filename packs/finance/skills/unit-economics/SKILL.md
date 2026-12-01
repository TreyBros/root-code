---
name: unit-economics
description: SaaS and subscription unit economics from a monthly metrics CSV. MRR growth, churn, LTV, CAC and the LTV:CAC ratio, Rule of 40. Use when asked about MRR, churn, LTV, CAC, unit economics, or SaaS metrics.
---

Compute the metrics a subscription business runs on, from one monthly CSV.

## Step 1 — read the metrics

Run the tool (in this skill's folder):

    python3 <skill folder>/metrics.py metrics.csv

CSV: one row per month with any of `month, mrr, customers, new_customers,
cac, gross_profit` (extra columns fine). It computes MRR growth rate and
compound growth, implied monthly churn (from customer counts), LTV (ARPU ÷
churn), LTV:CAC, CAC payback months, gross margin, and the Rule of 40 score
(growth% + margin%) for the latest month.

## Step 2 — report the story, not the table

1. **Size and trajectory.** Latest MRR and growth rate; say "compounding at
   X%/mo, doubling every ~N months" if growth is steady.
2. **The engine.** LTV:CAC and CAC payback. Under 3:1 the machine leaks;
   payback over 12 months means every new customer is a cash bet.
3. **The leak.** Implied monthly churn and what it costs annually: churn of c%
   means losing the whole revenue base about (12/c) months worth of effort.
4. **Rule of 40** for the latest month, one line: growth% + profit% vs 40.

Rules: if the CSV is missing churn inputs, derive what's derivable and say
what's assumed. Flag when growth is bought (CAC rising faster than MRR).
No benchmarks hand-waving — compute, then compare to the 3:1 / 12-month /
Rule-of-40 conventions, which are conventions, not laws.
