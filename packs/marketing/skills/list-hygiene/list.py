#!/usr/bin/env python3
"""Email list hygiene: syntax, duplicates, role accounts, domain mix. Stdlib only.

    list.py emails.csv [--column email] [--write clean.csv] [--top 10]

Reads one address per row (first column by default). Prints what is wrong with the
list and, with --write, saves the cleaned list: valid, deduplicated, one per line.
"""
import csv
import re
import sys
from collections import Counter

ROLE = {"info", "sales", "support", "admin", "hello", "contact", "help", "billing", "accounts",
        "team", "office", "mail", "enquiries", "inquiries", "jobs", "careers", "press", "marketing",
        "noreply", "no-reply", "postmaster", "webmaster", "abuse", "privacy"}
DISPOSABLE = {"mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "trashmail.com",
              "yopmail.com", "sharklasers.com", "throwawaymail.com", "getnada.com", "dispostable.com"}
CONSUMER = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "aol.com", "gmx.com",
            "protonmail.com", "proton.me", "live.com", "msn.com", "me.com", "ymail.com"}
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)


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


def addresses(path, column):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        first = f.readline()
        f.seek(0)
        if "@" not in first and "," in first:                    # a header row
            reader = csv.DictReader(f)
            key = next((k for k in reader.fieldnames or []
                        if (k or "").strip().lower() == (column or "").lower()), None) \
                or next((k for k in reader.fieldnames or [] if "mail" in (k or "").lower()), None) \
                or (reader.fieldnames or [""])[0]
            return [(r.get(key) or "").strip() for r in reader]
        return [line.strip().strip(",") for line in f if line.strip()]


def norm(addr):
    local, _, domain = addr.lower().partition("@")
    return local.split("+")[0].replace(".", "") + "@" + domain      # gmail dots and +tags are the same person


def main():
    opts, pos = _opts(sys.argv[1:])
    if not pos:
        print(__doc__.strip())
        return 1
    raw = addresses(pos[0], opts.get("column"))
    seen, clean, dups, invalid, role, disposable = {}, [], [], [], [], []
    for addr in raw:
        if not addr:
            continue
        if not EMAIL.match(addr):
            invalid.append(addr)
            continue
        key = norm(addr)
        if key in seen:
            dups.append(addr)
            continue
        seen[key] = True
        clean.append(addr)
        local, _, domain = addr.lower().partition("@")
        if local in ROLE:
            role.append(addr)
        if domain in DISPOSABLE:
            disposable.append(addr)

    domains = Counter(a.lower().partition("@")[2] for a in clean)
    corp = sum(n for d, n in domains.items() if d not in CONSUMER and d not in DISPOSABLE)
    print(f"{len(raw)} rows · {len(clean)} unique valid · {len(dups)} duplicates · {len(invalid)} invalid")
    if invalid:
        print("invalid: " + ", ".join(invalid[:5]) + (" ..." if len(invalid) > 5 else ""))
    print(f"consumer domains {len(clean) - corp} · business domains {corp} "
          f"({corp / max(len(clean), 1):.0%} business)")
    top = int(opts.get("top") or 10)
    print("top domains: " + ", ".join(f"{d} {n}" for d, n in domains.most_common(top)))
    if len(domains) and domains.most_common(1)[0][1] / max(len(clean), 1) > 0.25:
        print(f"  ! {domains.most_common(1)[0][0]} is {domains.most_common(1)[0][1] / len(clean):.0%} of the list: "
              f"deliverability rests on one provider's reputation")
    if role:
        print(f"role accounts ({len(role)}): " + ", ".join(role[:6]) + " — high complaint risk, filter them")
    if disposable:
        print(f"disposable domains ({len(disposable)}): " + ", ".join(disposable[:6]))
    if opts.get("write"):
        target = opts["write"] if isinstance(opts["write"], str) else "clean.csv"
        with open(target, "w", encoding="utf-8") as f:
            f.write("\n".join(clean) + "\n")
        print(f"wrote {target} ({len(clean)} addresses)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
