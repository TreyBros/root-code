---
name: utm-links
description: Build correctly tagged campaign URLs and check existing ones for missing, malformed or inconsistently spelled UTM parameters. Use when asked to make a tracked link, tag a campaign, or fix attribution that does not add up.
---

Untagged links are unattributable; inconsistently tagged links are worse, because
they look like they work.

## Step 1 — build or check

    python3 <skill folder>/utm.py --url https://acme.com/pricing --source linkedin \
        --medium paid-social --campaign q1-pricing-test
    python3 <skill folder>/utm.py --check links.txt        # one URL per line

Build lowercases and hyphenates every value. Check reports missing
source/medium/campaign, uppercase or underscore values, and the same channel
spelled more than one way.

## Step 2 — conventions to agree with the user

- `utm_source` = the platform (linkedin, google, newsletter), `utm_medium` = the
  type (paid-social, cpc, email, referral), `utm_campaign` = the initiative and
  date (q1-pricing-test).
- One spelling per channel, forever. If they already have a taxonomy, use
  theirs and say what you kept.
- `utm_content` for the creative variant, `utm_term` for the keyword. Never put
  dates in `utm_source`.

## Step 3 — report

Give the finished URL, then the naming rule in one line so the next person
matches it. If checking, list only the broken links and the one-off fix. Note
that UTM parameters leak: never tag internal links, or the landing page's own
analytics will overwrite the original source.
