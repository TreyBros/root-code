---
name: runway
description: Startup/Small Business Cash Runway Analysis. Computes burn rate, months of runway, and whether the burn is growing from a bank or ledger cash-flow CSV. Use when asked about runway, burn rate, or how long the cash lasts.
---

Work out how long the money lasts, and whether that's getting better or worse.

## Step 1 — read the cash movements

Run the tool (in this skill's folder) on a cash-account export (date, description,
amount — same flexible column detection as bank CSVs) or a ledger export:

    python3 <skill folder>/runway.py cash.csv --cash 184000
    python3 <skill folder>/runway.py cash.csv --cash 184000 --months 6     # use last 6 months only

It computes money in, money out, net burn per month (with its trend), the
variance of the burn (startups' burns are lumpy), and runway in months at the
current burn — plus the date the money runs out.

## Step 2 — say the hard thing first

1. **Runway in months** and the date of the last dollar at the current burn.
2. **The trend.** Is the burn growing month over month? A stable burn with
   9 months of runway is a plan; a burn growing 15%/month with 9 months of
   runway is the same runway and no plan at all.
3. **The lever.** How much monthly burn must fall (or revenue rise) to reach
   18 months of runway. Give the number.
4. One line on what the money actually goes out on (top 3 outflow categories).

Rules: revenue is money in, but name what it is from the descriptions — a
financing round is not revenue. If in ≈ out, say the business is at breakeven
instead of computing a nonsense runway. Report before recommending.
