---
name: peer-benchmark
description: Benchmark a private business or a company against public peers using SEC 10-K filings. Revenue, profit, margins, ROE, leverage, side by side. Use when asked how a business compares to competitors or public companies, or for peer financial ratios.
---

Compare a business's numbers against its public peers, using the peers' own
SEC filings — not analyst opinions.

## Step 1 — get the peers' figures

Run the tool (in this skill's folder), one ticker per public peer:

    python3 <skill folder>/fundamentals.py AAPL --years 3
    python3 <skill folder>/fundamentals.py MSFT --years 3
    python3 <skill folder>/fundamentals.py CRM --years 3

Each run prints the latest fiscal years of revenue, net income, EPS, assets,
liabilities, equity and dividends as filed with the SEC, plus revenue growth.

## Step 2 — the comparison

If the user gives their business's figures (revenue, profit, headcount, or a
simple P&L), put them in the same table as the peers and compute for every
column: net margin (net income ÷ revenue), return on equity (net income ÷
equity), and leverage (liabilities ÷ assets). Flag which peers are in a
different league on scale before comparing margins — a 2M business and a
2B business do not buy software the same way.

If the user has no figures yet, report the peer table and say exactly which
numbers to bring back for the comparison.

Rules: ratios from as-filed 10-K data with the fiscal year named. Rough
multiples get labeled rough. No "you should be more like Microsoft" advice —
compare, contextualize by scale, stop.
