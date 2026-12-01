---
name: contract-review
description: First-pass contract review: which standard clauses are present or missing, one-sided patterns, dates and amounts, with line quotes. Use when asked to review a contract, MSA, NDA, SOW or terms and conditions.
---

Read the contract like the party who has less power in it.

## Step 1 — the map

    python3 <skill folder>/clauses.py contract.txt

Lists 17 standard clauses with the line where each was found, the ones keyword
matching did not find, one-sided patterns (unilateral amendment, unlimited
liability, one-way indemnity, auto-renew traps, non-refundable fees), and every
date, day count and amount.

The matching is by keyword. A "not found" is a question, not a conclusion: read
the document for the clause under another name before saying it is missing.

## Step 2 — the review, in this order

1. **What could cost the most** — liability cap (is there one? is it a multiple
   of fees?), indemnities, payment terms and penalties, exclusivity, IP
   ownership. Quote the clause and line.
2. **What expires soonest** — term, renewal, notice windows. A 30-day notice on a
   12-month auto-renewal means one missed email is another year.
3. **What is one-sided** — unilateral change, sole discretion, immediate
   termination for them but not for the user, deemed acceptance.
4. **What is missing** — data protection, assignment, dispute resolution,
   insurance, force majeure. Missing terms fall back to the law of the governing
   jurisdiction, which may be worse than a negotiated clause.

## Step 3 — the output

A short list, most expensive first: clause, line, why it matters, and what to ask
for ("cap at 12 months of fees", "mutual indemnity", "30 days notice for both
parties"). Then the three questions for counsel.

Say the jurisdiction the document names and the one the user operates in. If they
differ, or the document is silent, that is the first thing to raise. You are not
giving legal advice: say what the document says, what is unusual, and what to ask.
