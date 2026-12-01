---
name: pipeline-forecast
description: Forecast the quarter from a deals CSV: weighted pipeline, coverage against quota, slipped and stale deals, concentration. Use when asked what will close, whether the quarter is covered, or to review a pipeline.
---

A forecast is a claim about the future; make the claim and show the evidence.

## Step 1 — run the numbers

    python3 <skill folder>/pipeline.py deals.csv --quota 400000 [--asof 2026-12-01] [--stale 30]

Column names are matched loosely: deal/account, stage, amount, probability, close
date, owner, last activity. Without a probability column it uses standard stage
weights and prints them; if the user has their own conversion rates, use theirs.

## Step 2 — read the four things that break forecasts

1. **Coverage.** Weighted pipeline ÷ quota. Under 1x there is a gap; under 3x a
   quarter is usually not covered in reality even though the arithmetic says so.
2. **Slippage.** Close date in the past and the deal still open. In small
   companies this is the biggest single source of missed quarters. Report the
   value and name the deals.
3. **Staleness.** No activity in 30 days. A deal nobody has touched is not a deal.
4. **Concentration.** One deal more than a quarter of the pipeline means the
   quarter is a coin flip; say so before the number.

## Step 3 — the report

One paragraph: the number you would put in front of a board, then the risk that
makes it wrong. Then the table. Then the three actions that most change the
number — usually: chase the slipped big one, drop the stale ones, and one deal to
pull forward.

Do not pad the forecast with optimistic probabilities to close the gap. Say "the
quarter is 67k short and here is what would have to be true" instead.
