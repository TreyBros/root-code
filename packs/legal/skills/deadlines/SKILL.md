---
name: deadlines
description: Pull the dates, term length and notice windows out of a contract and compute the renewal and last-day-to-give-notice dates. Use when asked when a contract renews, what the notice period is, or to build a renewal calendar.
---

Every auto-renewal is a deadline with an owner.

## Step 1 — get the dates

    python3 <skill folder>/deadlines/obligations.py contract.txt --start 2026-01-01 --ics renewals.ics

It finds the stated dates, the term length, the notice period and whether the
contract renews automatically, then computes each period end and the last day to
give notice. `--ics` writes a calendar file the owner can import. Flags override
what the document says, which is what you want when the term is in an order form.

## Step 2 — the calendar rules

- The dangerous date is **the notice date**, not the renewal date. Say it as a
  date and a weekday, plus how many days from today.
- If the document says notice must be *received* by that date, add a few days of
  buffer — email at 23:59 does not count.
- Recurring terms mean the deadline repeats: list the next three, not just one.
- Renewal price escalation (CPI, a stated percentage) belongs next to the date.
- If no notice period is stated, say the contract may not be terminable on
  notice — that is a finding, not a blank.

## Step 3 — the output

One line per obligation: what happens, the date, the last day to act, the owner.
Then the .ics file path. Then, if any deadline is inside 60 days, say it first and
say what to send: an email, a letter, or both if the contract specifies.
