#!/usr/bin/env python3
"""Build and check UTM-tagged links. Stdlib only.

    utm.py --url https://acme.com/pricing --source linkedin --medium social --campaign q1-launch
    utm.py --check links.txt      # one URL per line: missing, malformed or inconsistent tags

Conventions the check enforces: lowercase, hyphens not spaces or underscores, and
utm_source/utm_medium/utm_campaign always present. Reporting breaks if they vary.
"""
import re
import sys
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

REQUIRED = ("utm_source", "utm_medium", "utm_campaign")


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


def build(opts):
    url = opts.get("url")
    if not isinstance(url, str) or not url.startswith("http"):
        print("need --url https://...")
        return 1
    tags = {"utm_source": opts.get("source"), "utm_medium": opts.get("medium"),
            "utm_campaign": opts.get("campaign"), "utm_term": opts.get("term"),
            "utm_content": opts.get("content")}
    missing = [k for k in REQUIRED if not tags.get(k)]
    if missing:
        print("missing: " + ", ".join(missing) + " (all three are required to report on it)")
        return 1
    parts = urlparse(url)
    query = parse_qs(parts.query)
    for k, v in tags.items():
        if isinstance(v, str) and v:
            query[k] = [re.sub(r"[\s_]+", "-", v.strip().lower())]
    clean = [(k, v) for k, vs in query.items() for v in vs]
    print(urlunparse(parts._replace(query=urlencode(clean))))
    return 0


def check(path):
    urls = [u.strip() for u in open(path, encoding="utf-8", errors="replace") if u.strip()]
    bad = 0
    seen = {}
    for u in urls:
        q = parse_qs(urlparse(u).query)
        problems = []
        for k in REQUIRED:
            v = (q.get(k) or [""])[0]
            if not v:
                problems.append(f"no {k}")
            elif v != v.lower() or " " in v or "_" in v:
                problems.append(f"{k}={v!r} should be lowercase-hyphenated")
        for k in ("utm_source", "utm_medium", "utm_campaign"):
            if q.get(k):
                seen.setdefault(k, {}).setdefault(q[k][0], []).append(u)
        if problems:
            bad += 1
            print(f"  ! {u[:100]}\n    " + " · ".join(problems))
    for k, values in seen.items():
        variants = [v for v in values if len(values) > 1]
        if len(variants) > 1:
            print(f"  {k} has {len(variants)} spellings: " + ", ".join(sorted(values)[:8])
                  + " — one spelling per channel or the report splits in two")
    print(f"{len(urls)} links · {bad} with problems")
    return 0


def main():
    opts, pos = _opts(sys.argv[1:])
    if opts.get("check"):
        return check(pos[0] if pos else opts["check"])
    if opts.get("url"):
        return build(opts)
    print(__doc__.strip())
    return 1


if __name__ == "__main__":
    sys.exit(main())
