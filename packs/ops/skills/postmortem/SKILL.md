---
name: postmortem
description: Review an incident postmortem: missing sections, phase durations, action items without owners, blame language. Use when asked to write or review a postmortem, run an incident review, or find why an incident lasted as long as it did.
---

The point of a postmortem is one change you can verify, not a story.

## Step 1 — check the document

    python3 <skill folder>/postmortem.py incident.md

Reports missing sections, the timeline phases with durations (time to detect,
acknowledge, resolve), action items missing an owner or date, and blame language.

## Step 2 — the questions that produce a real finding

1. **Time to detect vs time to fix.** If detection is the bigger half, the
   investment is monitoring, not debugging. Say which half to work on.
2. **What made it possible?** Five whys until you reach a missing guard, check or
   default — not a person, and not "human error". If the answer is a person, ask
   what let one person do that alone.
3. **What made it worse?** Slow rollback, unclear owner, no runbook, alert
   noise. These are the cheapest fixes in the document.
4. **Action items**: every one a change with an owner and a date, and small
   enough to finish this month. "Improve monitoring" is not an action item.

## Step 3 — the output

A rewritten summary (three sentences: what broke, who felt it, what changed),
then the corrected timeline with durations, then the action items as a table of
change / owner / date / how you will verify it. Then one line on what would have
caught this earlier.

Blameless does not mean consequence-free: name the systemic gap precisely enough
that someone can be accountable for closing it.
