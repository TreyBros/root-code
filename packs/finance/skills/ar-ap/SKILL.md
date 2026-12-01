---
name: ar-ap
description: Accounts Receivable and Payable aging. Reads an invoices CSV, buckets by age (current/30/60/90+), computes DSO and who to chase first. Use when asked about outstanding invoices, collections, AR aging, or bills owed.
---

Turn an invoices list into a collections worklist.

## Step 1 — read the invoices

Run the tool (in this skill's folder):

    python3 <skill folder>/aging.py invoices.csv
    python3 <skill folder>/aging.py invoices.csv --side payable     # bills the business owes

CSV columns (any order): `invoice/customer` (or `vendor`), `issue_date`,
`due_date`, `amount`, optional `paid_date` (or `status` = paid/open). It
buckets open invoices into current / 1-30 / 31-60 / 61-90 / 90+ days past due,
totals each bucket, ranks who owes the most, and computes DSO (days sales
outstanding) if monthly revenue is present or estimable from the data.

## Step 2 — the worklist, not the dump

1. **The headline.** Total open AR, and what fraction is current vs overdue.
2. **The list that matters:** top 5 overdue invoices — customer, amount, days
   late, invoice number. That is the collection call list, in order.
3. **DSO** if computable, with one sentence: how many days on average cash
   sits outside the door, and whether that's drifting.
4. **Concentration risk.** If one customer holds more than a third of open AR,
   say so — that customer is the business's real bank.

Rules: dates in the past with no paid_date are overdue — don't soften that.
Never email a customer or draft a chase note unless asked.
