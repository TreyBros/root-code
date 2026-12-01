#!/usr/bin/env python3
"""First-pass contract review: which clauses are there, which are not, what is risky. Stdlib only.

    clauses.py contract.txt [--long]

Matches keywords, not intent: every finding is a line to read, and the quotes are
pulled from the document so nothing is taken on trust. Output is a review aid, not
legal advice.
"""
import re
import sys

CLAUSES = {
    "governing law": r"govern(?:ed|ing) (?:by )?(?:the )?laws?|choice of law|jurisdiction of",
    "limitation of liability": r"limitation of liability|shall not (?:be liable|exceed)|aggregate liability|liability (?:is|shall be) (?:limited|capped)",
    "indemnity": r"indemnif|hold harmless|defend (?:and hold)",
    "confidentiality": r"confidential information|non-?disclosure|confidentiality",
    "IP ownership / assignment": r"intellectual property|work product|inventions|assign(?:s|ed)? (?:to|all)|ownership of",
    "termination": r"terminat(?:e|ion) (?:of|for|upon)|right to terminate|may terminate",
    "payment terms": r"net \d+|payment (?:terms|due)|invoice(?:s)? (?:shall|will|are)|due within",
    "data protection": r"data protection|personal data|GDPR|CCPA|processor|data processing",
    "warranty": r"warrant(?:y|ies|s)|represents and warrants",
    "force majeure": r"force majeure|act of god|beyond (?:its|their) reasonable control",
    "assignment": r"assign(?:ment)? (?:of|this agreement)|may not assign|shall not assign",
    "dispute resolution": r"arbitrat|venue|dispute resolution|courts of",
    "auto-renewal": r"automatically renew|automatic(?:ally)? (?:renew|extend)|successive (?:term|period)",
    "non-solicit / non-compete": r"non-?solicit|non-?compet|shall not (?:solicit|compete)",
    "audit rights": r"audit(?:s|ing)? (?:right|of)|right to (?:audit|inspect)",
    "insurance": r"insurance|insured",
    "entire agreement": r"entire agreement|supersedes? all (?:prior|previous)",
}
RISKY = {
    "unlimited liability": r"without limitation of liability|unlimited liability|no limit on liability",
    "liability excludes the cap": r"nothing in this (?:section|clause) (?:shall )?limit",
    "sole discretion": r"sole (?:and absolute )?discretion",
    "unilateral change": r"may (?:modify|amend|change) (?:this|the) (?:agreement|terms) at any time|reserves? the right to (?:modify|amend)",
    "perpetual / irrevocable": r"perpetual(?:ly)?|irrevocabl[ey]",
    "worldwide rights": r"worldwide|throughout the (?:world|universe)",
    "deemed acceptance": r"deemed (?:to have )?(?:accepted|approved)|failure to (?:object|respond) (?:shall|will) (?:be )?deemed",
    "exclusive remedy": r"sole and exclusive remedy|exclusive remedy",
    "one-way indemnity": r"customer shall indemnify|client shall indemnify|you shall indemnify",
    "immediate termination": r"terminate (?:this agreement )?immediately|effective immediately",
    "no refunds": r"non-?refundable|no refunds?",
    "class action waiver": r"class action waiver|waive.{0,20}class action",
    "auto-renew trap": r"automatically renew.{0,120}(?:unless|until).{0,60}notice",
}
DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|"
                     r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
                     r"\s+\d{1,2},?\s+\d{4})\b", re.I)
NOTICE_RE = re.compile(r"\b(twenty|thirty|forty[- ]five|sixty|ninety|one hundred twenty|\d{1,3})\s*\(?\d{0,3}\)?\s*(?:calendar |business )?days?", re.I)
MONEY_RE = re.compile(r"(?:US\$|\$|€|£)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|k))?", re.I)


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


def sentences_with_lines(text):
    for i, line in enumerate(text.splitlines(), 1):
        for part in re.split(r"(?<=[.;])\s+", line.strip()):
            if part:
                yield i, part


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    text = sys.stdin.read() if pos[0] == "-" else open(pos[0], encoding="utf-8", errors="replace").read()
    if len(text.strip()) < 200:
        print("that document is very short: check you passed the whole contract")
    sents = list(sentences_with_lines(text))
    print(f"{len(text.split()):,} words · {len(text.splitlines())} lines")

    print("\nclauses found")
    missing = []
    for name, pattern in CLAUSES.items():
        hits = [(i, s) for i, s in sents if re.search(pattern, s, re.I)]
        if not hits:
            missing.append(name)
            continue
        line, quote = hits[0]
        print(f"  ✓ {name:<28} line {line:<5} {quote[:88]}")
    if missing:
        print("\nnot found by keyword (check before assuming they are absent)")
        for name in missing:
            print(f"  ✗ {name}")

    print("\npatterns worth reading closely")
    found = False
    for name, pattern in RISKY.items():
        hits = [(i, s) for i, s in sents if re.search(pattern, s, re.I)]
        if hits:
            found = True
            line, quote = hits[0]
            print(f"  ! {name:<24} line {line:<5} {quote[:88]}")
    if not found:
        print("  none of the usual one-sided patterns matched")

    dates = sorted({m.group(0) for m in DATE_RE.finditer(text)})
    notices = sorted({m.group(0) for m in NOTICE_RE.finditer(text)})
    money = sorted({m.group(0) for m in MONEY_RE.finditer(text)})
    if dates:
        print("\ndates in the document: " + ", ".join(dates[:12]))
    if notices:
        print("day counts: " + ", ".join(notices[:12]))
    if money:
        print("amounts: " + ", ".join(money[:12]))
    print("\nNext: read the quoted lines, list what you want changed, and send the list to counsel with "
          "the jurisdiction.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
