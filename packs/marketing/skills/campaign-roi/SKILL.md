---
name: campaign-roi
description: Campaign and channel economics from a spend/results CSV: CPL, CAC, ROAS, what to cut and where to move budget. Use when asked which marketing channel works, what a lead costs, or where to spend.
---

Answer with cost per customer, not cost per click.

## Step 1 — get the numbers out of the file

    python3 <skill folder>/campaign.py campaigns.csv [--currency £]

Column names are matched loosely: campaign/name, channel/source, spend/cost,
impressions, clicks, leads, customers/conversions, revenue/value. Missing
columns count as zero, so a leads-only export still works. Ask the user for the
date range and currency if the file does not say.

## Step 2 — the four numbers that decide the budget

1. **CAC per channel** — spend ÷ customers. Rank them. This is the ranking that
   matters; CPL only matters as a leading indicator.
2. **ROAS or payback** — revenue ÷ spend, or CAC ÷ margin per customer. A 6x
   ROAS on a 20% margin is still under water; say so.
3. **The reallocation** — if one channel's CAC is more than 1.5x the best, name
   the exact amount to move and what it buys at the better rate. The tool
   computes it; do not round it away.
4. **Sample size** — under ~10 customers per channel the CAC is noise. Say
   "too few conversions to tell" instead of picking a winner from noise.

## Step 3 — report

Lead with the single most useful sentence ("Retargeting is your cheapest
customer at $441; the podcast sponsorship has cost $4,500 per customer and never
paid back"). Then the table. Then the one recommended change.

Never total impressions as an achievement. Never compare CAC across channels
with different attribution windows without saying so.
