#!/usr/bin/env python3
"""Lint a cold email or LinkedIn message before you send it. Stdlib only.

    outreach.py draft.md [--subject "quick question"] [--max-words 125]

Checks length, subject line, spam triggers, links, personalisation, who the copy
is about, and whether there is exactly one ask. It does not rewrite.
"""
import re
import sys

SPAM = {"free", "guarantee", "guaranteed", "risk-free", "risk free", "act now", "limited time",
        "click here", "buy now", "no obligation", "100%", "cheap", "urgent", "don't miss",
        "cash", "extra income", "make money", "opportunity of a lifetime", "all caps", "winner"}
FILLER = {"just", "quickly", "reaching out", "touch base", "circle back", "synergy", "leverage",
          "solution", "world-class", "cutting-edge", "hope this finds you well", "bumping",
          "wanted to", "i'd love to"}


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
    lines = [l for l in text.splitlines() if l.strip()]
    subject = opts.get("subject")
    if not subject and lines and lines[0].lower().startswith("subject:"):
        subject, lines = lines[0].split(":", 1)[1].strip(), lines[1:]
    body = "\n".join(lines)
    words = re.findall(r"[A-Za-z0-9'%$€£@.-]+", body)
    max_words = int(opts.get("max-words") or 125)
    problems, good = [], []

    print(f"{len(words)} words · {len(lines)} lines")
    if len(words) < 30:
        problems.append("very short: is there enough for them to decide anything?")
    if len(words) > max_words:
        problems.append(f"{len(words)} words is over {max_words}: cut the middle paragraph, not the ask")
    else:
        good.append("length is in range for a cold message")

    if subject:
        print(f"subject: {subject!r} ({len(subject)} chars)")
        if len(subject) > 55:
            problems.append("subject over 55 characters gets cut off on a phone")
        if subject.isupper() or sum(1 for c in subject if c.isupper()) > len(subject) * 0.5:
            problems.append("subject is mostly capitals: reads as spam")
        if subject.lower().startswith(("re:", "fwd:", "follow up", "following up")):
            problems.append("fake reply/forward in the subject — trust is expensive to rebuild")
        if any(w in subject.lower() for w in SPAM):
            problems.append("spam trigger in the subject")
        if not re.search(r"[a-z]", subject):
            problems.append("subject has no words")
    elif lines:
        problems.append("no subject line: pass --subject or start the file with 'Subject: ...'")

    low = body.lower()
    hits = sorted({w for w in SPAM if w in low})
    if hits:
        problems.append("spam words: " + ", ".join(hits))
    notes = len(re.findall(r"https?://|www\.", body))
    if notes > 1:
        problems.append(f"{notes} links: one at most, and only if it is the thing you are asking them to see")
    if re.search(r"\battached\b|\battachment\b|\bsee attached\b", low):
        problems.append("mentions an attachment — cold attachments get filtered and never opened")
    fillers = sorted({w for w in FILLER if w in low})
    if fillers:
        problems.append("filler: " + ", ".join(fillers[:6]))
    if re.search(r"\{[a-z_]+\}", body):
        problems.append("unfilled template variable " + re.search(r"\{[a-z_]+\}", body).group(0))
    if re.search(r"\b(?:i am|i'm|we are|we're|our)\b", low) and not re.search(r"\byou\b", low):
        problems.append("about you, not them: no 'you' anywhere")
    if not re.search(r"\?", body):
        problems.append("no question: cold email is a conversation starter, not an announcement")
    asks = len(re.findall(r"\b(?:can we|could we|would you|are you|do you|shall we|worth a|open to)\b", low))
    if asks > 2:
        problems.append(f"{asks} asks: pick one, the smallest one that moves the deal")
    if not re.search(r"\b(?:tuesday|wednesday|thursday|monday|friday|next week|this week|\d{1,2}(?:am|pm))\b",
                     low):
        problems.append("no concrete time: 'any time next week' costs them a decision")
    greet = ("hi", "hey", "hello", "dear", "good morning", "good afternoon")
    first = next((l for l in lines if not l.strip().lower().rstrip(",").startswith(greet)), "")
    if len(first.split()) > 25:
        problems.append("first line is long: it decides whether the rest is read")
    if first and not any(w in first.lower() for w in ("you", "your", "their", "they", "your team", "saw", "noticed")):
        problems.append("first line is about you, not them: open with what you noticed about their situation")
    else:
        good.append("opens on the reader, not on you")

    print("\nwhat works: " + "; ".join(good) if good else "")
    if problems:
        print("fix before sending:")
        for p in problems:
            print(f"  · {p}")
    else:
        print("no structural problems: it is short, specific and asks for one thing")
    print("\nThe list and the offer still decide whether it works. A perfect email to the wrong person is still junk.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
