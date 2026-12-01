---
name: copy-check
description: Audit marketing copy for readability, jargon, hedging, passive voice, "we vs you" and a missing call to action. Use when asked to review, tighten or critique landing page, email or ad copy.
---

Critique the draft, then edit it. Do not praise it.

## Step 1 — measure

    python3 <skill folder>/copy.py draft.md [--max-grade 9] [--max-sentence 22]

It reports reading ease and grade, words per sentence, you/we balance, passive
constructions, jargon and hedge hits with line numbers, and whether there is a
call to action. Paste a file path, not a paraphrase.

## Step 2 — the edit that matters most

In order of impact:

1. **Specificity.** Every jargon word (world-class, seamless, innovative,
   solution) is a fact you have not found yet. Replace with a number, a name or a
   customer quote. Give the rewrite, not the instruction.
2. **The first sentence.** It should name the reader's problem, not the
   company's existence. Offer two alternatives.
3. **One call to action**, imperative, with what happens next and how long it
   takes.
4. **Cut hedging** that removes commitment ("may help", "could potentially").
   Marketing copy that cannot commit is copy that will not convert.

## Step 3 — report

Show the top 3 problems with the before/after line, then the rewritten draft.
Keep the author's voice: fix the weakness, not the personality. Never lengthen
the copy — a rewrite that adds words is usually a worse rewrite.
