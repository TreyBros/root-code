# Root's future: packs, personas, and where the ecosystem is going

> **Status (2026-11-30).** Phase 1 and 2 are built and tested. `packs/` holds
> finance, marketing, sales, legal and ops; `rootcode/packs.py` discovers them;
> `/pack`, `/finance`, `/legal` … switch; the brief goes into the system prompt
> and the skills and commands are filtered. Phase 3 — the eval set — is not
> started, so section 3's open question ("how do you know a pack is good?")
> is still the real one.

Research date: 2026-11-30. This document answers one question — *is the future
one agent that switches roles (`/finance`, `/sales`), or separate agents?* — and
turns the answer into a build plan. No code changes are proposed until you pick
the direction at the end.

## 1. What the research actually found

**Agent Skills is now an open standard, not a vendor feature.**
Anthropic announced Agent Skills on 2025-10-16 and, on 2025-12-18, published it
as an open standard with a spec at agentskills.io, a partner directory, and
org-wide skill management. The spec is deliberately small: a skill is a folder
with `SKILL.md` (name + description, minimum) plus optional `scripts/`,
`references/`, `assets/`.

**Skills load by progressive disclosure, in three stages:** name+description at
startup, full body when the model asks for it, bundled files only when the
instructions point at them. Root already implements exactly this (`skills.py`:
descriptions in the system prompt, `skill` tool for the body, file listing in
the result).

**Skills are already slash commands in Claude Code.** Their docs describe skill
names *becoming* command names, argument passing, and "stack several skills in
one message". So the "type /finance and become a finance agent" pattern is where
the standard is converging — but with a twist: skills are *also* model-invoked.
They are not modes you toggle so much as capabilities the model reaches for.

**The ecosystem is enormous and has gone vertical.**
- `anthropics/skills`: 202,872 stars, 23,742 forks (updated 2026-11-16).
- 121,621 GitHub repos match "claude skills".
- Vertical packs are among the most-starred: `marketingskills` 63,635 stars,
  `scientific-agent-skills` ~59k, `awesome-claude-skills` 80,737.
- Nobody has a serious open-source *business accounting* pack — the gap this
  repo just filled.

**The runtime layer is converging separately from the content layer.**
Claude Code's stack is now: skills (content) → plugins (bundling) → subagents
(isolated context) → hooks/scheduling (triggers) → MCP (external systems). Each
is a distinct concept. "Persona" is not one of them.

## 2. Interpretation: is /finance the future?

Partly — and the distinction matters:

- **User-invoked role switching is real and growing** (`/finance`, `/sales`).
  Cheap to build, great for discoverability, and it is how the standard's
  command naming works.
- **But a role is not just a prompt.** A finance agent that can't keep books is
  a costume. The value is the tools + data sources + reporting discipline, which
  is what `finance/` already ships.
- **Auto-invocation is the stronger half.** A user won't type `/finance` before
  every question. Skills that trigger from their descriptions are what make the
  agent feel smart. Root already has the machinery.
- **Pure persona-switching has a real failure mode:** context dilution. Root
  caps listed skills at 50; a "sales master" prompt that also lists 40 finance
  skills is worse at both jobs than a focused one. Switching should *filter*
  context, not just add words.

**Conclusion: build pack switching, not personas.** A pack = a named bundle of
skills + commands + tools + a short operating brief, which filters what the
model can see. The persona is a side effect of focus, not a character sheet.

## 3. Plan — three phases

### Phase 1 — Packs as data (no core changes, ~a day)

Define a pack manifest format and make `finance/` the reference implementation:

```
packs/finance/
  PACK.md            # name, description, when to use, operating brief
  skills/*/SKILL.md  # exactly today's format — standard-compatible
  commands/*.md      # exactly today's format
```

`install.sh` copies a pack into `~/.rootcode/packs/finance/` and links its
skills/commands. Switching = choosing which pack's folders are visible
(Phase 2 makes this live).

Exit test: one install command, `/finance` works, skills trigger without being
named.

### Phase 2 — A pack loader in the core (~150 lines, the only core change)

- `settings.py`: department dir `~/.rootcode/packs/`.
- `packs.py`: discover `PACK.md` manifests; expose `active` pack; a `/pack`
  command to list and switch; `--pack finance` flag.
- Filter: `skills.folders()` and `commands.COMMAND_DIRS` gain the active pack's
  directories; the system prompt gains the pack's operating brief (a paragraph,
  not a persona essay).
- Session behavior: switching packs starts a fresh conversation (context
  hygiene) but keeps per-pack history, so `--continue` resumes the finance
  thread, not the coding one.
- Nothing about the loop, tools, or providers changes.

Exit test: `/pack finance` → only finance skills listed → ask an accounting
question → correct tool fires; `/pack` alone → back to general coding.

### Phase 3 — Prove it with evals (~2 days)

A pack is only as good as its trigger accuracy. Add `evals/`:

- 10–15 tasks per pack with expected tool calls (e.g. "here's a trial balance,
  is it balanced?" must call `ledger.py`, must not hallucinate numbers).
- A runner that scores: right skill triggered, right tool called, output
  arithmetic correct. Run it before/after any pack change.
- This is also the answer to "how do you know the sales pack is good?" — you
  don't, without this.

### Later (only if packs prove out)

- Publish packs independently (each is standard-compatible; a pack repo works
  in Claude Code, Cursor, and Root unchanged).
- Marketplace surface: `rootcode pack install <git-url>`.
- The `rootfinance` launcher stays as a product-shaped entry point for packs
  that deserve their own binary.

## 4. Decisions to make (my recommendation in bold)

1. **Naming**: "packs" vs "modes" vs "roles". **Packs** — it describes content,
   not behavior, and matches the ecosystem's language.
2. **Switching resets the conversation?** **Yes, start fresh by default**;
   `--continue` resumes the pack's last thread. Mixing a coding context into an
   accounting question is how confident wrong answers happen.
3. **One home or one home per pack?** **One home** (`~/.rootcode`) with packs as
   folders, plus the `ROOT_HOME` override for product-shaped packs like
   `rootfinance`. Already works today.
4. **How big can a pack's brief be?** **Under 20 lines.** Every token spent on
   persona is a token not spent on the task. Tools and skills carry the weight.
5. **Do packs own tools, or share them?** **Share the tool layer**; packs bring
   data sources and reporting rules, not reimplementations of `read`/`edit`.
6. **What proves a pack is done?** **The eval set in Phase 3.** No pack ships
   without it.

## 5. What this means for "Root is basic"

Basic is the feature. The harness is ~2.3k lines precisely so the verticals can
be data. Every line added to the core is a line that has to be right for finance,
sales, legal and ops at once. The plan above adds one small mechanism (pack
loading) and keeps everything else — skills, tools, commands — in packs, where
it can be versioned, swapped and published separately.

## 6. Open questions for you

- Is `/finance` meant to be a *mode* (persistent until switched) or a *one-shot*
  ("answer this as a finance person, then back")? Both are buildable; the
  first is a pack, the second is closer to today's slash commands.
- Should packs be shareable as repos now (standard-compatible), or kept inside
  root-code until they're proven?
- Is a public `rootfinance` worth a separate brand, or is "Root, with the
  finance pack" the clearer pitch?
