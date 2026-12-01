---
name: list-hygiene
description: Clean and audit an email list: invalid addresses, duplicates, role accounts, disposable domains, provider concentration. Use when asked to clean a list, check deliverability, or prep a campaign send.
---

Bad addresses cost more than missing ones: they burn sender reputation.

## Step 1 — audit

    python3 <skill folder>/list.py emails.csv [--column email] [--write clean.csv]

Reports invalid syntax, duplicates (including `+tag` and dot variants of the same
mailbox), role accounts (info@, sales@), known disposable domains, consumer vs
business split, and the top domains. `--write` saves the cleaned list.

## Step 2 — what to tell the user

1. **The numbers**: rows in, unique valid out, duplicates, invalid.
2. **What to remove before sending**, and why — role accounts generate
   complaints, disposable domains generate bounces, and both damage the domain
   that carries the rest of the list.
3. **Concentration**: if one provider is more than a quarter of the list, a
   single reputation event lands on a quarter of the pipeline. Say it plainly.
4. **What the audit cannot see**: hard bounces, spamtrap hits, engagement. Only
   the sending platform knows those; ask for its bounce and complaint rates
   before advising a send size.

Never say a list is "clean" — say what was checked and what was not.
