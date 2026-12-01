#!/usr/bin/env python3
"""Currency conversion with ECB reference rates. Stdlib only, no key.

    fx.py 1000 USD EUR            convert
    fx.py USD JPY --rate          just the rate
    fx.py USD EUR --history 3m    daily rates to spot a trend (m or y suffix)
    fx.py 500 USD JPY --when 2025-01-15   a past date's rate
"""
import datetime as dt
import json
import sys
import urllib.request

API = "https://api.frankfurter.dev/v1"
CCY_URL = API + "/currencies"


def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def _opts(argv):
    """--flag value (space form) and --flag=value both work; bare --flag is True.
    Returns (opts, positionals) with flag values excluded from the positionals."""
    out, pos, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            if "=" in a:
                out[a.split("=")[0].lstrip("-")] = a.split("=", 1)[1]
            elif i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                out[a.lstrip("-")] = argv[i + 1]
                i += 1
            else:
                out[a.lstrip("-")] = True
        else:
            pos.append(a)
        i += 1
    return out, pos


def main():
    opts, pos = _opts(sys.argv[1:])
    a = [x.upper() for x in pos]
    if not a:
        raise SystemExit(__doc__)
    if opts.get("when"):
        q = f"/{opts['when']}"                          # historical single date
        j = get(API + q + "?base=" + a[-2] + "&symbols=" + a[-1])
        rate = j["rates"].get(a[-1])
        print(f"{j['date']}: 1 {a[-2]} = {rate} {a[-1]}")
        if len(a) == 3:
            print(f"  {a[0]} {a[-2]} = {float(a[0]) * rate:,.2f} {a[-1]}")
        return
    if opts.get("history"):
        span = int(str(opts["history"]).rstrip("my") or 90)
        unit = str(opts["history"])[-1]
        if unit == "m":
            span = {"1m": 30, "3m": 90, "6m": 180, "1y": 365}.get(str(opts["history"]), span * 30)
        elif unit == "y":
            span = span * 365
        end, start = dt.date.today(), dt.date.today() - dt.timedelta(days=span)
        j = get(f"{API}/{start}..{end}?base={a[-2]}&symbols={a[-1]}")
        rates = sorted(j["rates"].items())
        window = rates[-span:]
        vals = [v[a[-1]] for _, v in window if a[-1] in v]
        if not vals:
            raise SystemExit(f"Error: no history for {a[-2]} -> {a[-1]}")
        print(f"{a[-2]}->{a[-1]} last {span}d   now {vals[-1]}   low {min(vals)}   high {max(vals)}   "
              f"change {(vals[-1] / vals[0] - 1) * 100:+.1f}%")
        for d, v in window[::max(span // 20, 1)]:
            if a[-1] in v:
                print(f"  {d}  {v[a[-1]]}")
        return
    base, quote = (a[-2], a[-1]) if len(a) >= 2 else (a[0], "EUR")
    if opts.get("rate"):
        j = get(f"{API}/latest?base={base}&symbols={quote}")
        print(f"1 {base} = {j['rates'][quote]} {quote}   ({j['date']}, ECB reference)")
        return
    amount, base, quote = float(a[0]), a[1], a[2]
    j = get(f"{API}/latest?base={base}&symbols={quote}")
    rate = j["rates"][quote]
    print(f"{amount:,.2f} {base} = {amount * rate:,.2f} {quote}")
    print(f"rate {rate}   ({j['date']}, ECB reference — mid-market; your bank/card will take ~0.5-3% on top)")


if __name__ == "__main__":
    try:
        main()
    except KeyError as e:
        names = get(CCY_URL)
        raise SystemExit(f"Error: currency {e} not supported. Supported: {', '.join(sorted(names))}.")
