---
name: fx-check
description: Convert currencies and check exchange rates using ECB reference rates, for pricing and invoicing abroad. Use when asked about exchange rates, converting an invoice amount, or whether a quoted FX rate is fair.
---

Convert currencies with the European Central Bank's daily reference rates —
for invoicing, pricing foreign customers, and checking quotes.

Run the converter (in this skill's folder):

    python3 <skill folder>/fx.py 1000 USD EUR          what a $1000 invoice is in euros
    python3 <skill folder>/fx.py USD JPY --rate        just the rate
    python3 <skill folder>/fx.py USD EUR --history 3m  trend, to time a big invoice
    python3 <skill folder>/fx.py 500 USD JPY --when 2025-01-15   the rate on a past date

Supported: any currency in the ECB list. Crypto is not supported here.

For business use, say the things that hit the invoice:

- The conversion and the rate, with the date. Weekends show Friday's rates.
- For "is now a good time to invoice": show the `--history` trend; never
  predict currencies.
- Mid-market reference rates are what banks quote each other. Your bank or
  payment processor takes 0.5–3% on top — on a 20k invoice that's real money.
  Quote the customer in their currency and name your own spread if you buffer.
- If invoicing in a foreign currency, one line on who carries the FX risk
  until it's paid.
