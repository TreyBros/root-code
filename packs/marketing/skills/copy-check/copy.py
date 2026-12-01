#!/usr/bin/env python3
"""Lint marketing copy: readability, jargon, hedging, voice, CTA. Stdlib only.

    copy.py draft.md [--max-grade 9] [--max-sentence 22]

Prints a score and every offending line, in file order. It measures; it does not
rewrite. Use it before you publish, and again after the edit.
"""
import re
import sys

WEASEL = {"very", "really", "quite", "extremely", "incredibly", "truly", "literally", "actually",
          "simply", "just", "solution", "platform", "leverage", "synergy", "seamless", "robust",
          "cutting-edge", "world-class", "best-in-class", "innovative", "disruptive", "revolutionary",
          "game-changer", "game changer", "next-generation", "empower", "unlock", "elevate",
          "holistic", "turnkey", "bleeding-edge", "future-proof", "paradigm"}
HEDGES = {"may", "might", "could", "possibly", "potentially", "arguably", "somewhat", "relatively",
          "perhaps", "generally", "usually", "hopefully"}
CALLS = ("start", "get", "try", "book", "download", "join", "request", "see", "read", "claim",
         "buy", "sign up", "schedule", "talk to", "watch", "subscribe", "apply", "reserve")


def sentences(text):
    text = re.sub(r"\s+", " ", re.sub(r"^[#>*\-\d.\s]+", "", text, flags=re.M))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) > 1]


def syllables(word):
    word = word.lower().strip(".,!?;:\"'()[]")
    if not word:
        return 0
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and n > 1 and not word.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def passive(text):
    return len(re.findall(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", text, re.I))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__.strip())
        return 1
    opts = {a.split("=")[0].lstrip("-"): (a.split("=", 1)[1] if "=" in a else True)
            for a in sys.argv[1:] if a.startswith("--")}
    text = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8", errors="replace").read()
    if not text.strip():
        print("nothing to read")
        return 1
    max_grade = float(opts.get("max-grade") or 9)
    max_sentence = int(opts.get("max-sentence") or 22)

    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    sents = sentences(text)
    syl = sum(syllables(w) for w in words)
    wps = len(words) / max(len(sents), 1)
    flesch = 206.835 - 1.015 * wps - 84.6 * (syl / max(len(words), 1))
    grade = max(0.0, 0.39 * wps + 11.8 * (syl / max(len(words), 1)) - 15.59)
    print(f"{len(words)} words · {len(sents)} sentences · {wps:.1f} words/sentence")
    print(f"reading ease {flesch:.0f} ({'plain' if flesch >= 60 else 'heavy' if flesch < 40 else 'ok'}) · "
          f"grade {grade:.1f}{'  ↑ too dense' if grade > max_grade else ''}")
    pron_you = len(re.findall(r"\b(?:you|your|yours)\b", text, re.I))
    pron_we = len(re.findall(r"\b(?:we|our|us|ours)\b", text, re.I))
    print(f"voice: you {pron_you} · we {pron_we}"
          f"{'  ↑ talks about itself more than the reader' if pron_we > pron_you else ''}")
    pas = passive(text)
    print(f"passive constructions: {pas}{'  ↑ name the actor' if pas > max(1, len(sents) // 5) else ''}")
    long_sents = [(i, s) for i, s in enumerate(sents) if len(s.split()) > max_sentence]
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        for w in sorted(WEASEL):
            if re.search(r"\b" + re.escape(w) + r"\b", low):
                hits.append((i, "jargon", w, line.strip()[:90]))
        for w in sorted(HEDGES):
            if re.search(r"\b" + re.escape(w) + r"\b", low):
                hits.append((i, "hedge", w, line.strip()[:90]))
        if line.count("!") and line.count("!") > 1:
            hits.append((i, "shout", "!!", line.strip()[:90]))
    if long_sents:
        print(f"\n{len(long_sents)} sentences over {max_sentence} words:")
        for _, s in long_sents[:6]:
            print(f"  · {s[:110]}")
    if hits:
        print(f"\n{len(hits)} flags:")
        for line, kind, word, snippet in hits[:25]:
            print(f"  {line:>4}  {kind:<6} {word:<14} {snippet}")
    has_cta = any(s.lower().startswith(CALLS) or f" {c} " in s.lower() for s in sents for c in CALLS)
    print(f"\ncall to action: {'found' if has_cta else 'MISSING — say what to do next'}")
    print("Numbers beat adjectives: replace each jargon hit with a fact, a number or a name.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
