---
name: cold-outreach
description: Write and lint cold emails and LinkedIn messages: one specific first line, one ask, no spam triggers. Use when asked to write outreach, a cold email sequence, or to fix a message that gets no replies.
---

Cold outreach is a specific observation plus a small ask. Nothing else.

## Step 1 — lint what exists

    python3 <skill folder>/outreach.py draft.md [--subject "..."]

Checks length, subject line, spam triggers, links, personalisation, whether the
first line is about them, and whether there is exactly one ask.

## Step 2 — the structure that works

1. **Subject** — 3-6 words, specific, no fake "Re:", no capitals. `Quick
   question about your finance ops` beats `Revolutionary platform for CFOs`.
2. **First line** — something true about their situation that you actually
   noticed: a hire, a funding round, a spreadsheet they complained about publicly.
   If you did not notice anything, you do not have a reason to write yet.
3. **The problem, one sentence** — in their words, not your category.
4. **The proof, one sentence** — a named customer and a number, or a demo.
5. **The ask** — the smallest next step, with a specific time: "worth 15 minutes
   Tuesday or Wednesday?" Not "let me know if interested".

## Step 3 — the rewrite

Under 100 words. No attachments, one link at most, no bullet lists in cold email.
Deliver the rewrite, then two alternative first lines, then the follow-up (three
touches, each adding something new — never "just bumping this").

If the offer is weak or the list is wrong, say so: copy cannot fix a bad offer,
and it is unfair to imply it can.
