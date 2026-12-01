---
name: vendor-spend
description: Annualise vendor and subscription spend from a CSV, find duplicate tools, unused seats and renewals coming up. Use when asked to cut costs, review subscriptions, or build a vendor list.
---

Subscriptions are the cheapest cost to cut and the easiest to forget.

## Step 1 — annualise everything

    python3 <skill folder>/spend.py vendors.csv [--headcount 40] [--days 90]

Columns: vendor, amount, cycle (monthly/annual/quarterly), renewal date, owner,
category, seats. Monthly figures are multiplied by 12 so a $720/month tool is
judged as $8,640/year, which is the number that changes behaviour.

## Step 2 — the four cuts, in order of size

1. **Duplicates.** Two tools in one category (docs, communication, storage) is a
   consolidation, not a negotiation. Name both and the combined annual cost.
2. **Unused seats.** Cost per seat above ~$400/year is worth a usage audit. Ask
   the owner for the admin console's active-user count before renewing.
3. **Renewals inside the window.** The renewal date is the only leverage you
   have; after it passes you have none. List date, days, owner.
4. **The long tail.** Anything under a few hundred a year is not worth a meeting;
   say so instead of producing a list of 40 tools to "review".

## Step 3 — report

Total annual, cost per head, the top five lines, then the specific cuts with the
owner who has to approve each. Never recommend cancelling a tool you cannot see
the usage of — say what to check. Note that annual prepay is often cheaper but
locks the decision in for a year; that trade belongs in the recommendation.
