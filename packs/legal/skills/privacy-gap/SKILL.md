---
name: privacy-gap
description: Check a privacy policy or terms page for missing GDPR and CCPA disclosures, vague statements, and stale dates. Use when asked to review a privacy policy, write one, or check compliance before a launch.
---

A privacy policy is a description of what the product actually does. Start there.

## Step 1 — check the text against the disclosure list

    python3 <skill folder>/privacy.py privacy-policy.md [--asof 2026-12-01]

It reports 27 disclosures found or not found (controller identity, purposes,
legal basis, retention, transfers, data subject rights, opt-out of sale/sharing,
non-discrimination, and so on), vague statements that will not survive scrutiny,
and how old the "last updated" date is.

## Step 2 — separate the three kinds of gap

1. **Not disclosed but true** — write the disclosure. This is the easy fix.
2. **Disclosed but not true** — the policy claims something the product does not
   do (e.g. "we do not sell data" with a pixel that shares it). This is the
   dangerous one; the fix is in the product, not the document.
3. **Neither true nor disclosed** — a decision for the owner: stop doing it, or
   start disclosing it.

Ask for: which jurisdictions their customers are in, what analytics and ad
pixels are installed, where data is stored and processed, and who the vendors
are. Without those four answers the review is a checklist, and say so.

## Step 3 — the output

The missing disclosures grouped by risk, the false statements quoted exactly, and
the three product decisions only the owner can make. Recommend counsel for
anything involving transfers outside the user's region, special-category data, or
children. Never claim a policy "is compliant".
