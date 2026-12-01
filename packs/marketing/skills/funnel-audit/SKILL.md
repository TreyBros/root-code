---
name: funnel-audit
description: Find where a funnel leaks, step by step, and price the leak. Use when asked why signups are low, where users drop off, or what converting better is worth.
---

Find the one step worth fixing, and say what fixing it is worth.

## Step 1 — get the stage counts, in order

    python3 <skill folder>/funnel.py funnel.csv [--value 240]
    python3 <skill folder>/funnel.py --stages "visits=12000,signups=900,activated=400,paid=120" --value 240

Two columns: stage, count. `--value` is what one final conversion is worth, which
is what turns a percentage into a business number. If the user has not said,
use their price or average order value and label the assumption.

## Step 2 — read it honestly

- The biggest step-to-step drop is the candidate, not the answer. **Check
  tracking first**: a 2% visit-to-signup on a healthy page is usually a broken
  event, not a design problem.
- Compare a step to itself over time, or to an industry reference the user
  supplies. Do not invent benchmarks.
- The leak's price is lost volume × downstream conversion × value. The tool does
  it; quote its number and the assumption behind it.
- Fixing a leak is worth more when the steps after it are healthy. Say which
  steps are fine so the user does not touch them.

## Step 3 — one recommendation

Name the step, the experiment (one change, one hypothesis, a sample size), and
the metric that decides it. Not three experiments at once.
