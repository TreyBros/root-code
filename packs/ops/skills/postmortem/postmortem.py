#!/usr/bin/env python3
"""Review an incident postmortem: missing sections, phase durations, action items. Stdlib only.

    postmortem.py incident.md

Reads a markdown postmortem, computes how long each phase took from the timeline,
and checks that every action item has an owner and a date. Blameless is a
structural test here: it looks for blame language and recommends the system cause.
"""
import re
import sys
from datetime import datetime, timedelta

SECTIONS = {
    "summary": r"^#+\s*(?:summary|overview|what happened)",
    "impact": r"^#+\s*impact",
    "timeline": r"^#+\s*timeline|^#+\s*chronology",
    "detection": r"^#+\s*(?:detection|how we found out|alerting)",
    "root cause": r"^#+\s*(?:root cause|cause|why)",
    "resolution": r"^#+\s*(?:resolution|mitigation|fix|how it was fixed)",
    "action items": r"^#+\s*(?:action items|next steps|follow.?ups|todos)",
}
BLAME = ("human error", "operator error", "careless", "should have known", "failed to follow",
         "mistake by", "incompetent", "didn't check", "did not check", "blame")
PHASES = (("detected", r"\b(?:detected|alert(?:ed)?|noticed|monitoring)\b"),
          ("acknowledged", r"\b(?:acknowledged|responder|on.?call (?:paged|joined)|triaged)\b"),
          ("mitigated", r"\b(?:mitigat|workaround|rolled back|failover|stopped the)\w*"),
          ("resolved", r"\b(?:resolved|recovered|restored|closed|all clear)\b"))
TIME_RE = re.compile(r"\b(?:(\d{4}-\d{2}-\d{2})[ T])?(\d{1,2}):(\d{2})\b")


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


def parse_time(line, base):
    m = TIME_RE.search(line)
    if not m:
        return None
    day = m[1]
    if day:
        try:
            return datetime.strptime(day, "%Y-%m-%d").replace(hour=int(m[2]), minute=int(m[3]))
        except ValueError:
            return None
    return base.replace(hour=int(m[2]), minute=int(m[3]))


def human(delta):
    minutes = int(delta.total_seconds() // 60)
    return f"{minutes // 60}h{minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    text = open(pos[0], encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    heads = [(i, l.strip()) for i, l in enumerate(lines) if l.strip().startswith("#")]
    print(f"{len(text.split()):,} words · {len(heads)} sections")
    missing = [name for name, pattern in SECTIONS.items()
               if not re.search(pattern, text, re.I | re.M)]
    if missing:
        print("missing sections: " + ", ".join(missing))
    else:
        print("all standard sections present")

    timeline = [(i, l) for i, l in enumerate(lines, 1) if re.search(r"\b\d{1,2}:\d{2}\b", l)]
    if not timeline:
        print("\nno timeline timestamps (HH:MM): without them no duration can be checked")
    else:
        base = datetime(2000, 1, 1)
        marks = {}
        for i, line in timeline:
            when = parse_time(line, base)
            if not when:
                continue
            marks.setdefault("first", when)
            marks["last"] = when
            phase = next((name for name, pattern in PHASES if re.search(pattern, line, re.I)), None)
            if phase and phase not in marks:
                marks[phase] = when
        span = marks.get("last", base) - marks.get("first", base)
        if span < timedelta(0):                              # crossed midnight
            span += timedelta(days=1)
        print(f"\ntimeline: {len(timeline)} entries over {human(span)}")
        order = ["first", "detected", "acknowledged", "mitigated", "resolved", "last"]
        shown = [(k, marks[k]) for k in order if k in marks]
        for k, when in shown:
            label = "first activity" if k == "first" else ("last activity" if k == "last" else k)
            print(f"  {when:%H:%M}  {label}")
        if "detected" in marks and "resolved" in marks:
            mttr = marks["resolved"] - marks["detected"]
            if mttr < timedelta(0):
                mttr += timedelta(days=1)
            print(f"  time to resolve (detected → resolved): {human(mttr)}")
        if "acknowledged" in marks and "detected" in marks:
            ack = marks["acknowledged"] - marks["detected"]
            print(f"  time to acknowledge: {human(ack if ack >= timedelta(0) else ack + timedelta(days=1))}"
                  + ("  ← longer than the incident itself: fix paging, not people" if ack > span / 3 else ""))
        if not any(k in marks for k in ("detected", "mitigated", "resolved")):
            print("  no phase keywords on the timeline lines: label each entry (detected, mitigated, resolved)")

    actions = []
    in_actions = False
    for i, line in enumerate(lines, 1):
        if line.strip().startswith("#"):
            in_actions = bool(re.search(SECTIONS["action items"], line, re.I))
            continue
        if in_actions and re.match(r"\s*(?:[-*]|\d+\.)\s+\S", line):
            actions.append(line.strip())
    if actions:
        no_owner = [a for a in actions if not re.search(r"@\w+|owner[:=]|\b[A-Z][a-z]+ \(", a)]
        no_date = [a for a in actions if not re.search(r"\b\d{4}-\d{2}-\d{2}\b|\bby (?:end of )?\w+", a, re.I)]
        print(f"\naction items: {len(actions)}")
        if no_owner:
            print(f"  {len(no_owner)} without an owner: " + "; ".join(a[:60] for a in no_owner[:3]))
        if no_date:
            print(f"  {len(no_date)} without a date: " + "; ".join(a[:60] for a in no_date[:3]))
        if not no_owner and not no_date:
            print("  every item has an owner and a date")
        specific = sum(1 for a in actions if re.search(r"\b(add|remove|change|set|document|automate|test|"
                                                       r"alert|dashboard|runbook|limit|retry|timeout)\b", a, re.I))
        if specific < len(actions):
            print(f"  {len(actions) - specific} read like intentions, not changes: write the change "
                  f"('add a disk alert at 85%'), not 'improve monitoring'")
    elif "action items" not in missing:
        print("\naction items section is empty: an incident without a change will happen again")

    hits = [(i, l.strip()) for i, l in enumerate(lines, 1)
            if any(w in l.lower() for w in BLAME)]
    if hits:
        print("\nblame language (people are not the root cause, the system that let them act is)")
        for i, l in hits[:5]:
            print(f"  line {i:<4} {l[:90]}")
        print("  rewrite as: which guard, check or default was missing that made this mistake possible?")

    root = ""
    for i, line in enumerate(lines):
        if re.search(SECTIONS["root cause"], line, re.I):
            root = " ".join(lines[i:i + 8])
            break
    if root and len(root) < 200:
        print("\nroot cause is short: check it names a mechanism and a missing guard, not just an event")
    print("\nFinish with: what we changed, who owns it, and the date we check it happened.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
