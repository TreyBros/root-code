#!/usr/bin/env python3
"""Privacy notice disclosure check (GDPR / CCPA shaped). Stdlib only.

    privacy.py privacy-policy.md [--asof 2026-12-01] [--jurisdiction gdpr|ccpa|both]

Reports which required disclosures the text makes, which it misses, and which
statements are too vague to count. A keyword check: read the hits before relying
on them. Not legal advice.
"""
import re
import sys
from datetime import date, datetime

CHECKS = {
    "controller identity": r"\b(?:we are|company|inc\.|ltd\.?|llc|limited|gmbh)\b.{0,60}(?:controller|responsible for)",
    "contact for privacy requests": r"privacy@|dpo@|data protection officer|contact us (?:at|via).{0,40}(?:email|form)",
    "categories of data collected": r"categories of (?:personal )?(?:data|information)|types of (?:data|information) we collect|we collect.{0,40}(?:name|email|address)",
    "purposes of processing": r"(?:we|process).{0,40}(?:in order to|to provide|for the purpose)|purposes? of (?:processing|use)",
    "legal basis": r"legal basis|legitimate interest|performance of a contract|consent",
    "recipients / sharing": r"share.{0,40}(?:third part|service provider|processor|partner)|recipients|we do not sell",
    "international transfers": r"international transfer|outside the (?:eea|european economic area|uk)|standard contractual clauses|adequacy",
    "retention period": r"retain(?:ed|)? (?:for|until|as long)|retention period|how long we keep",
    "right of access": r"right (?:of|to) access|request a copy of",
    "right to erasure": r"right to (?:erasure|be forgotten|deletion)|delete your (?:data|information)",
    "right to rectification": r"right to (?:rectif|correct)|correct (?:inaccurate|your)",
    "right to restriction": r"right to restrict|restriction of processing",
    "right to portability": r"data portability|right to portability|machine-readable",
    "right to object": r"right to object",
    "withdraw consent": r"withdraw (?:your )?consent",
    "complain to an authority": r"supervisory authority|data protection authority|ico\.org\.uk|complaint.{0,40}authority",
    "automated decisions": r"automated decision|profiling|automated processing",
    "security measures": r"encrypt|technical and organisational|security measures|safeguards",
    "cookies": r"cookies?|tracking technologies",
    "children's data": r"children|under (?:the age of )?(?:13|16)",
    "sale / sharing opt-out": r"do not sell|opt.out of (?:the )?sale|share my personal information|global privacy control",
    "right to know (CCPA)": r"right to know|categories of personal information (?:we|that we)",
    "right to limit sensitive data": r"sensitive personal information|limit the use of",
    "non-discrimination": r"non-?discrimination|will not discriminate|different price",
    "authorized agent": r"authori[sz]ed agent",
    "financial incentives": r"financial incentive|reward program",
    "business purposes": r"business purpose|commercial purpose",
}
VAGUE = {
    "may change without notice": r"(?:may|reserves? the right to) (?:update|change|modify).{0,60}at any time",
    "reasonable efforts": r"reasonable (?:efforts|steps)|appropriate (?:measures|safeguards)(?! that)",
    "from time to time": r"from time to time",
    "may share with partners": r"may share.{0,40}(?:partners|third parties)(?! )",
    "not limited to": r"including but not limited to",
}
DATE_RE = re.compile(r"(?:last (?:updated|revised)|effective)[:\s]+([A-Za-z]+ \d{1,2},? \d{4}|\d{4}-\d{2}-\d{2})", re.I)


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


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    text = sys.stdin.read() if pos[0] == "-" else open(pos[0], encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    print(f"{len(text.split()):,} words · {len(lines)} lines · scope "
          f"{opts.get('jurisdiction') or 'gdpr + ccpa'}")

    present, missing = [], []
    for name, pattern in CHECKS.items():
        hit = next(((i, l) for i, l in enumerate(lines, 1) if re.search(pattern, l, re.I)), None)
        (present if hit else missing).append((name, hit))

    print(f"\ndisclosed ({len(present)}/{len(CHECKS)})")
    for name, hit in present:
        print(f"  ✓ {name:<30} line {hit[0]}")
    if missing:
        print(f"\nnot found ({len(missing)}) — add or confirm each before publishing")
        for name, _ in missing:
            print(f"  ✗ {name}")

    print("\nvague statements")
    for name, pattern in VAGUE.items():
        hits = [(i, l) for i, l in enumerate(lines, 1) if re.search(pattern, l, re.I)]
        if hits:
            print(f"  ! {name:<26} line {hits[0][0]}: {hits[0][1].strip()[:80]}")

    m = DATE_RE.search(text)
    if m:
        raw = m.group(1)
        for fmt in ("%B %d, %Y", "%B %d %Y", "%Y-%m-%d"):
            try:
                when = datetime.strptime(raw, fmt).date()
                asof = datetime.strptime(opts["asof"], "%Y-%m-%d").date() if opts.get("asof") else date.today()
                age = (asof - when).days
                print(f"\nlast updated {when} ({age // 30} months ago)"
                      + (" — over a year old with auto-renewal and new tools in it: review it" if age > 365 else ""))
                break
            except ValueError:
                continue
    else:
        print("\nno 'last updated' date found — readers and regulators both look for it")
    print("\nA policy is a description of what you actually do. Check each statement against the product "
          "before adding a missing disclosure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
