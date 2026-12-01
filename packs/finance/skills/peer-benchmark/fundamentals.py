#!/usr/bin/env python3
"""Company fundamentals from the company's own SEC filings (XBRL). Free, no key.

    fundamentals.py AAPL            latest annual figures
    fundamentals.py AAPL --years 5  five most recent fiscal years
"""
import json
import sys
import urllib.request

UA = {"User-Agent": "root-code research script admin@example.com"}
TAGS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "NetIncomeLoss",
        "EarningsPerShareBasic", "Assets", "Liabilities", "StockholdersEquity",
        "CommonStockDividendsPerShareDeclared",
        "CostOfGoodsAndServicesSold", "CostOfRevenue")
LABELS = {"Revenues": "revenue", "RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
          "NetIncomeLoss": "net income", "EarningsPerShareBasic": "EPS (basic)",
          "Assets": "total assets", "Liabilities": "total liabilities",
          "StockholdersEquity": "shareholders' equity",
          "CommonStockDividendsPerShareDeclared": "dividend/share",
          "CostOfGoodsAndServicesSold": "cost of revenue", "CostOfRevenue": "cost of revenue"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def cik(symbol):
    j = get("https://www.sec.gov/files/company_tickers.json")
    for v in j.values():
        if v["ticker"].upper() == symbol:
            return f"CIK{v['cik_str']:010d}", v["title"]
    raise SystemExit(f"Error: {symbol} not found in the SEC ticker list. Is it US-listed?")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    symbol = args[0].upper()
    years = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--years=")), 1)
    cid, title = cik(symbol)
    by_year = {}
    for tag in TAGS:
        try:
            j = get(f"https://data.sec.gov/api/xbrl/companyconcept/{cid}/us-gaap/{tag}.json")
        except Exception:
            continue                                    # not every company reports every tag
        units = next(iter(j.get("units", {}).values()), [])
        for u in units:
            if u.get("form") not in ("10-K", "10-K/A") or not u.get("end"):
                continue                                # annual figures as originally filed
            key = (u.get("fy") or u["end"][:4], u["end"])
            by_year.setdefault(key, {})[tag] = (u.get("val"), u.get("filed", ""))
    if not by_year:
        raise SystemExit(f"Error: no annual XBRL figures found for {symbol}.")
    recent = sorted(by_year)[-years:]
    print(f"{title} ({symbol}) — from SEC 10-K filings, as filed")
    for key in recent:
        figs, (fy, end) = by_year[key], key
        filed = next(iter(figs.values()))[1]
        parts = []
        for tag, label in LABELS.items():
            if tag not in figs:
                continue
            val = figs[tag][0]
            big = label in ("revenue", "net income", "cost of revenue", "total assets", "total liabilities",
                            "shareholders' equity") and abs(val) >= 1e9
            parts.append(f"{label} {val / 1e9:.2f}B" if big else f"{label} {val:,.2f}")
        rev = (figs.get("Revenues") or figs.get("RevenueFromContractWithCustomerExcludingAssessedTax") or (None,))[0]
        ni = (figs.get("NetIncomeLoss") or (None,))[0]
        eq = (figs.get("StockholdersEquity") or (None,))[0]
        li = (figs.get("Liabilities") or (None,))[0]
        cost = (figs.get("CostOfGoodsAndServicesSold") or figs.get("CostOfRevenue") or (None,))[0]
        if rev and ni:
            parts.append(f"net margin {ni / rev * 100:.1f}%")
        if rev and cost:
            parts.append(f"gross margin {(rev - cost) / rev * 100:.1f}%")
        if ni and eq:
            parts.append(f"ROE {ni / eq * 100:.1f}%")
        if li and rev and eq:
            parts.append(f"leverage (L/A) {li / (li + eq) * 100:.0f}%")
        print(f"FY{fy} (ended {end}, filed {filed}): " + "; ".join(parts))
    if len(recent) >= 2:
        revs = [by_year[k].get("Revenues") or by_year[k].get("RevenueFromContractWithCustomerExcludingAssessedTax")
                for k in recent]
        revs = [(k, v[0]) for k, v in zip(recent, revs) if v]
        if len(revs) >= 2:
            (k0, v0), (k1, v1) = revs[-2], revs[-1]
            print(f"revenue {v0 / 1e9:.2f}B (FY{k0[0]}) -> {v1 / 1e9:.2f}B (FY{k1[0]}): {(v1 / v0 - 1) * 100:+.1f}%")


if __name__ == "__main__":
    main()
