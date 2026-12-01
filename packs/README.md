# Root packs

One harness, many experts. A pack is a folder: a `PACK.md` brief, `skills/` with
`SKILL.md` and a stdlib-only Python tool each, and `commands/` as markdown.

Switching to a pack changes three things — which skills the model can see, which
`/commands` exist, and a short operating brief at the top of the system prompt.
The loop, the tools, the providers and the permission modes never change.

| pack | for | skills |
|---|---|---|
| `finance` | running the money | books-keeper, ar-ap, runway, unit-economics, peer-benchmark, fx-check |
| `marketing` | demand and messaging | campaign-roi, funnel-audit, copy-check, list-hygiene, utm-links, positioning |
| `sales` | closing and renewing | pipeline-forecast, renewals, cold-outreach, win-loss, discovery |
| `legal` | contracts and obligations | contract-review, privacy-gap, deadlines, counsel-brief |
| `ops` | the machine that runs | vendor-spend, capacity, postmortem, sop |

## Use

```sh
packs/install.sh                # all of them → ~/.rootcode/packs
rootcode --pack=finance         # start in a mode
rootcode                        # then:
/pack                           # list the modes
/pack finance                   # switch (starts a fresh conversation)
/finance                        # same thing
/pack general                   # back to the general harness, every skill
```

Switching starts a new conversation on purpose: carrying a coding context into an
accounting question is how confident wrong answers happen. The old one stays
saved — `/resume` brings it back. The active pack is remembered across sessions
(`CONFIG["pack"]`), so tomorrow's `rootcode` opens in the same mode.

## A pack, in full

```
packs/finance/
  PACK.md                     frontmatter + the operating brief (under 20 lines)
  README.md                   the longer story, for humans
  skills/books-keeper/
    SKILL.md                  name, description, and how to report
    ledger.py                 the tool (stdlib only, no network, no keys)
    sample-books.beancount
  commands/books.md           /books → sends this as the prompt
```

`PACK.md`:

```markdown
---
name: finance
title: Root Finance
description: Business finance and accounting: books, AR/AP, cash runway.
---
You are a finance expert for a small business ...
```

Any pack also works in a project: put it in `.root/packs/<name>/` and it shadows
the installed one of the same name, exactly like `.root/skills/`.

## Writing one

1. Pick the three tasks someone in the role does every week. One skill each.
2. Make the tool produce the numbers, so the model never guesses arithmetic.
3. Write the reporting rules in the brief: what to say first, what never to
   claim, what to hand to a professional.
4. Install it, switch to it, and ask a real question. If the wrong skill fires,
   the description is wrong — that is the whole tuning loop.

Every skill is standard-compatible: the same folder works in Claude Code and any
agent that reads `SKILL.md`.
