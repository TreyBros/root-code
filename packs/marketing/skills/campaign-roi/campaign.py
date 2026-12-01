#!/usr/bin/env python3
"""Campaign economics from a spend/results CSV. Stdlib only.

    campaign.py campaigns.csv [--currency $] [--period months]

CSV columns are matched by name: campaign, channel, spend, impressions, clicks,
leads, customers, revenue. Any missing column is treated as zero, so a leads-only
file works. Prints cost per lead, cost per customer, ROAS and what to cut.
"""
import csv
import sys


def rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            yield {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}


def pick(cols, *needles):
    return next((c for c in cols if any(n in c for n in needles)), None)


def num(v):
    v = str(v).replace(",", "").strip(" '\"$€£%")
    if v.startswith("(") and v.endswith(")"):
        v = "-" + v[1:-1]
    try:
        return float(v)
    except ValueError:
        return 0.0


def _opts(argv):
    """--flag value (space form) and --flag=value both work; bare --flag is True."""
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


def money(x, cur):
    return f"{cur}{x:,.0f}" if abs(x) >= 100 else f"{cur}{x:,.2f}"


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    cur = opts.get("currency") or "$"
    data = list(rows(pos[0]))
    if not data:
        print(f"{pos[0]}: no rows")
        return 1
    cols = list(data[0])
    c = {"name": pick(cols, "campaign", "name", "ad set", "adset", "utm_campaign"),
         "channel": pick(cols, "channel", "source", "platform", "network"),
         "spend": pick(cols, "spend", "cost", "budget", "amount"),
         "impressions": pick(cols, "impression", "views", "reach"),
         "clicks": pick(cols, "click", "visit", "session"),
         "leads": pick(cols, "lead", "mql", "signup", "sign-up", "form"),
         "customers": pick(cols, "customer", "conversion", "deal", "sale", "order", "won"),
         "revenue": pick(cols, "revenue", "value", "sales amount", "gmv")}
    for need in ("spend", "leads", "customers", "revenue"):
        if not c[need]:
            print(f"warning: no {need} column found; treating it as zero", file=sys.stderr)
    if not c["leads"] and not c["customers"]:
        print("need at least a leads or customers column to say anything useful", file=sys.stderr)
        return 1

    out = []
    for r in data:
        g = lambda k: num(r.get(c[k], 0)) if c[k] else 0.0
        spend, leads, cust, rev = g("spend"), g("leads"), g("customers"), g("revenue")
        row = {"name": r.get(c["name"]) if c["name"] else "all", "channel": (r.get(c["channel"]) if c["channel"] else "") or "—",
               "spend": spend, "leads": leads, "cust": cust, "rev": rev,
               "clicks": g("clicks"), "impr": g("impressions")}
        row["cpl"] = spend / leads if leads else None
        row["cac"] = spend / cust if cust else None
        row["roas"] = rev / spend if spend else None
        out.append(row)

    tot = {k: sum(r[k] for r in out) for k in ("spend", "leads", "cust", "rev", "clicks", "impr")}
    print(f"{len(out)} campaigns · spend {money(tot['spend'], cur)} · leads {tot['leads']:,.0f} · "
          f"customers {tot['cust']:,.0f} · revenue {money(tot['rev'], cur)}")
    if tot["spend"] and tot["cust"]:
        print(f"blended: CPL {money(tot['spend'] / tot['leads'], cur) if tot['leads'] else '—'} · "
              f"CAC {money(tot['spend'] / tot['cust'], cur)} · ROAS {tot['rev'] / tot['spend']:.2f}x")
    print(f"{'campaign':<24}{'channel':<12}{'spend':>10}{'leads':>7}{'CPL':>9}{'cust':>6}{'CAC':>9}{'ROAS':>7}")
    for r in sorted(out, key=lambda r: -(r["cac"] if r["cac"] is not None else 0)):
        cpl = money(r["cpl"], cur) if r["cpl"] is not None else "—"
        cac = money(r["cac"], cur) if r["cac"] is not None else "—"
        roas = f"{r['roas']:.2f}x" if r["roas"] is not None else "—"
        print(f"{r['name'][:23]:<24}{r['channel'][:11]:<12}{r['spend']:>10,.0f}{r['leads']:>7,.0f}"
              f"{cpl:>9}{r['cust']:>6,.0f}{cac:>9}{roas:>7}")

    spenders = [r for r in out if r["spend"] >= tot["spend"] * 0.02]
    if len(spenders) > 1:
        paid = [r for r in spenders if r["cust"]]
        if paid:
            best = min(paid, key=lambda r: r["cac"])
            worst = max(paid, key=lambda r: r["cac"])
            print(f"\nbest CAC: {best['name']} at {money(best['cac'], cur)} · "
                  f"worst: {worst['name']} at {money(worst['cac'], cur)}")
            if worst["cac"] > best["cac"] * 1.5 and worst["spend"]:
                moved = worst["spend"]
                gain = moved / best["cac"] - moved / worst["cac"]
                print(f"moving {money(moved, cur)} from {worst['name']} to {best['name']} buys about "
                      f"{gain:,.1f} more customers at the better rate")
        losers = [r for r in spenders if r["roas"] is not None and r["roas"] < 1 and r["spend"]]
        if losers:
            print("under water (revenue below spend): " + ", ".join(r["name"] for r in losers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
