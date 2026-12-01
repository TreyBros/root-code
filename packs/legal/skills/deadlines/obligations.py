#!/usr/bin/env python3
"""Contract dates, terms and notice windows — and the deadline each one implies. Stdlib only.

    obligations.py contract.txt [--start 2026-01-01] [--term-months 12] [--notice-days 30] [--ics out.ics]

Finds every date, term length and notice period in the text. When the term and
notice are known (from the document or the flags) it computes the renewal date
and the last day to give notice, and can write them as a calendar file.
"""
import re
import sys
from datetime import date, datetime, timedelta, timezone

MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], 1)}
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
       "ten": 10, "eleven": 11, "twelve": 12, "eighteen": 18, "twenty-four": 24, "thirty-six": 36,
       "twenty": 20, "thirty": 30, "forty-five": 45, "sixty": 60, "ninety": 90, "one hundred twenty": 120}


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


def number(word):
    word = word.strip().lower()
    return NUM.get(word) or (int(word) if word.isdigit() else None)


def dates(text):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", line):
            try:
                out.append((date(int(m[1]), int(m[2]), int(m[3])), i, line.strip()[:100]))
            except ValueError:
                pass
        for m in re.finditer(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2}),?\s+(\d{4})\b", line, re.I):
            out.append((date(int(m[3]), MONTHS[m[1].lower()], int(m[2])), i, line.strip()[:100]))
        for m in re.finditer(r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})\b", line, re.I):
            out.append((date(int(m[3]), MONTHS[m[2].lower()], int(m[1])), i, line.strip()[:100]))
    return out


def parse_box(opts, text):
    box = {"start": None, "term_months": None, "notice_days": None, "auto": False}
    if opts.get("start"):
        box["start"] = datetime.strptime(opts["start"], "%Y-%m-%d").date()
    if opts.get("term-months"):
        box["term_months"] = int(opts["term-months"])
    if opts.get("notice-days"):
        box["notice_days"] = int(opts["notice-days"])
    flat = re.sub(r"\s+", " ", text)          # clauses wrap across lines: search the whole text, joined
    for line in (flat,):
        low = line.lower()
        m = re.search(r"(?:initial )?term of (\w+(?:-\w+)?|\d+)\s*(?:\(\d+\)\s*)?(month|year)s?", low) or \
            re.search(r"continues? for (?:\w+\s+)?\(?(\d+)\)?\s*(month|year)s?", low)
        if m and not box["term_months"]:
            n = number(m[1].rstrip("()"))
            if n:
                box["term_months"] = n * (12 if m[2].startswith("year") else 1)
        m = re.search(r"(\w+(?:-\w+)?|\d{1,3})\s*\(?\d{0,3}\)?\s*(?:calendar |business )?days?[’']?\s*(?:prior |written )?notice", low) \
            or re.search(r"notice.{0,40}?(\w+(?:-\w+)?|\d{1,3})\s*\(?\d{0,3}\)?\s*days?", low)
        if m and not box["notice_days"]:
            n = number(m[1])
            if n:
                box["notice_days"] = n
        if re.search(r"automatic(?:ally)? (?:renew|extend)|successive (?:term|period)", low):
            box["auto"] = True
    return box


def add_months(d, months):
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
                      31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    text = sys.stdin.read() if pos[0] == "-" else open(pos[0], encoding="utf-8", errors="replace").read()
    found = dates(text)
    box = parse_box(opts, text)
    print(f"start: {box['start'] or '(not stated — pass --start)'} · "
          f"term: {str(box['term_months']) + ' months' if box['term_months'] else '(not stated)'} · "
          f"notice: {str(box['notice_days']) + ' days' if box['notice_days'] else '(not stated)'} · "
          f"auto-renew: {'yes' if box['auto'] else 'not found'}")

    events = []
    if box["start"] and box["term_months"]:
        start, term = box["start"], box["term_months"]
        notice = box["notice_days"]
        print(f"\n{'period':<8}{'ends':<14}{'give notice by':<16}{'notice window'}")
        for n in range(1, 4):
            ends = add_months(start, term * n)
            if notice:
                last = ends - timedelta(days=notice)
                print(f"{n:<8}{ends}    {last}        {notice} days")
                events.append((last, f"Last day to give notice ({n}) — contract ends {ends}"))
            else:
                print(f"{n:<8}{ends}    (no notice period found)")
            events.append((ends, f"Contract period {n} ends"))
    elif found:
        print("\nNo term + start pair to compute from: listing the dates the document states.")
    if found:
        print("\ndates in the document")
        for when, line, quote in sorted(found):
            print(f"  {when}  line {line:<4} {quote}")
    if not found and not box["start"]:
        print("\nno dates found at all: check the file is the whole contract")

    if opts.get("ics") and events:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Root//obligations//EN", "CALSCALE:GREGORIAN"]
        for when, what in events:
            lines += ["BEGIN:VEVENT", f"UID:{when}-{abs(hash(what)) % 100000}@root", f"DTSTAMP:{stamp}",
                      f"DTSTART;VALUE=DATE:{when:%Y%m%d}", f"SUMMARY:{what}", "END:VEVENT"]
        lines.append("END:VCALENDAR")
        with open(opts["ics"], "w", encoding="utf-8") as f:
            f.write("\r\n".join(lines) + "\r\n")
        print(f"\nwrote {opts['ics']} ({len(events)} events) — import it before the next renewal, not after")
    if box["auto"] and box["notice_days"]:
        print("\nAuto-renewal with notice: the contract renews itself unless someone acts before the "
              "notice date. Put that date in a calendar with the owner's name on it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
