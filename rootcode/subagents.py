"""Subagents and swarms: another agent with its own context, and a team of them on a shared board.

The `task` tool runs one subagent: it starts with a clean conversation and a brief, works, and hands
back a report. `/swarm <task>` runs a coordinator that splits the work, a team of workers that go at
the pieces in parallel, and a verifier that checks the result and sends problems back to whoever
wrote the code.

Two rules keep this honest in a terminal, which has one input line and no sandbox:

- A subagent never asks a question. In approve and plan mode it can only read, so there is nothing to
  ask about; only auto mode gives it write access. The verifier may run commands in any mode, because
  running the tests is the whole point of it.
- Subagents never get the task tool, so they can't spawn agents of their own, and they don't get the
  todo tool, because the plan on screen belongs to the main conversation.
"""

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait

from .modes import read_only
from .settings import state
from .tools import TOOLS, clip, tool
from .ui import ACCENT, BOLD, DIM, GREEN, GREY, RED, RESET, YELLOW, spinner, tidy_path, width

SUB_TOOLS = ("read", "glob", "bash", "write", "edit", "skill")   # what a subagent may use, if enabled
MAX_WORKERS = 5                                                  # workers in one swarm
MAX_ROUNDS = 30                                                  # model calls per subagent
PARALLEL = 4                                                     # requests in flight at once
REPORT_CHARS = 700                                               # a report, as it goes on the board


class Ticker:
    """Stream events for a subagent: counted, never drawn. Two agents writing at once would tangle the
    spinner, so a subagent's output is a line or two when it finishes, not a live transcript."""

    def __init__(self):
        self.chars = self.thought = self.calls = 0
        self.writes = []                                        # files this agent changed

    def text(self, s):
        self.chars += len(s)

    def progress(self, s):
        self.chars += len(s)

    def reasoning(self, s):
        self.thought += len(s)

    def tool(self, name):
        self.calls += 1

    def done(self):
        pass


class Report:
    """What a subagent hands back: its answer, how long it took, what it touched, and what went wrong."""

    def __init__(self, name, role, brief):
        self.name, self.role, self.brief = name, role, brief
        self.text, self.error, self.seconds, self.calls, self.writes = "", None, 0.0, 0, []

    @property
    def ok(self):
        return not self.error and bool(self.text)

    def line(self):
        took = f"{self.seconds:.0f}s" if self.seconds < 60 else f"{int(self.seconds // 60)}m {int(self.seconds % 60)}s"
        bits = [took, f"{self.calls} tool{'s' if self.calls != 1 else ''}"]
        changed = len(set(self.writes))
        if changed:
            bits.append(f"{changed} file{'s' if changed != 1 else ''} changed")
        if self.error:
            bits.append(self.error)
        return " · ".join(bits)


class Board:
    """The append-only message board a swarm talks on: briefs, reports, the verifier's verdict."""

    def __init__(self):
        self.posts, self.lock = [], threading.Lock()

    def post(self, author, kind, text):
        with self.lock:
            self.posts.append((author, kind, (text or "").strip()))

    def render(self, chars=9000):
        """Every post, oldest first, each one capped. The newest matter most, so the tail wins."""
        with self.lock:
            posts = list(self.posts)
        text = "\n\n".join(f"@{a} [{k}]\n{t[:REPORT_CHARS]}" for a, k, t in posts)
        return text if len(text) <= chars else "…\n\n" + text[-chars:]


def writable():
    """Subagents change files only in auto mode. Anywhere else they read: a background agent can't stop to
    ask, and guessing on the user's behalf is how a harness loses trust."""
    return state.mode == "auto"


def tools_for(write, allow_bash=None):
    """The tool specs a subagent gets: fewer when it can't write, and never task or todo."""
    allow_bash = write if allow_bash is None else allow_bash
    specs = []
    for name in SUB_TOOLS:
        found = TOOLS.get(name)
        if not found or (found.enabled and not found.enabled()):
            continue
        if found.edits and not write:
            continue
        if name == "bash" and not allow_bash:
            continue
        specs.append(found.spec())
    return specs


def execute(name, raw, write, allow_bash=False, writes=None):
    """Run one tool for a subagent: no permission prompts, and the same errors-as-text contract."""
    try:
        args = json.loads(raw or "{}")
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
    except ValueError as e:
        return f"Error: the arguments were not valid JSON ({e}). Send a JSON object."
    found = TOOLS.get(name)
    if found is None or name not in SUB_TOOLS or (found.enabled and not found.enabled()):
        return (f"Error: there is no tool named {name}. "
                f"Available: {', '.join(s['name'] for s in tools_for(write, allow_bash))}.")
    if found.edits and not write:
        return ("Error: this subagent is read-only, so it can't change files. Describe the change you would "
                "make in your report instead.")
    if name == "bash" and not (write or allow_bash) and not read_only(str(args.get("command", ""))):
        return ("Error: this subagent is read-only, so it can only run commands that only look "
                "(ls, cat, rg, git status, and the like).")
    try:
        result = clip(str(found.run(**args)))
    except Exception as e:                  # bad arguments, missing file, permissions...
        return f"Error: {type(e).__name__}: {e}"
    if writes is not None and found.edits and args.get("path"):
        writes.append(str(args["path"]))
    return result


def _call(messages, system, tools, ticker, tag):
    """One model call for a subagent, logged like any other. It leaves the main context, and the token
    count on the status bar, alone: that belongs to the conversation on screen."""
    from .agent import log_call               # agent.py imports this module, so this waits until runtime
    from .providers import chat, think_level
    entry = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "provider": state.provider, "model": state.model,
             "think": think_level(), "agent": tag,
             "context_est": (len(system) + len(json.dumps(messages))) // 4}
    try:
        reply = chat(state.provider, state.key, state.model, system, messages, tools, ticker,
                     think=think_level())
        entry.update(stop=reply.stop, tools=[c["name"] for c in reply.calls], usage=reply.usage)
        return reply
    except BaseException as e:
        entry["error"] = "interrupted" if isinstance(e, KeyboardInterrupt) else str(e)[:200]
        raise
    finally:
        entry.update(text_tokens=ticker.chars // 4, thinking_tokens=ticker.thought // 4)
        log_call(entry)


def system_for(name, brief, write, owns=""):
    """A subagent's system prompt: the harness, this project, its own brief, and the rules of the team."""
    from .agent import system_prompt
    parts = [system_prompt(),
             f"You are {name}, one agent on a team, working on your own piece of a bigger task in the same "
             "folder as the others. You cannot see their conversations, and nothing from earlier in this "
             "session carries over: your brief and the files on disk are all you have.",
             f"Your job:\n{brief}"]
    if owns:
        parts.append(f"You own: {owns}\nChange only what your brief makes yours. If your piece needs a change "
                     "somewhere else, say so in your report instead of making it.")
    parts.append("You can read files, run commands and change files." if write else
                 "You can read files and run commands that only look. You can't change files: say what you "
                 "would change in your report instead.")
    parts.append("Do the work, then reply with a short report: what you did, the files you touched, anything "
                 "you couldn't do and why, and how you checked it. No preamble, no offer to help further.")
    return "\n\n".join(parts)


def run(name, brief, role="worker", write=None, allow_bash=None, extra="", cancel=None):
    """Run one subagent to completion and return its report. A model or tool error costs this agent, not
    the whole swarm, so it comes back as an error on the report rather than an exception."""
    write = writable() if write is None else write
    report = Report(name, role, brief)
    ticker, started = Ticker(), time.time()
    cancel = cancel or threading.Event()
    messages = [{"role": "user", "content": brief + (f"\n\n{extra}" if extra else "")}]
    system, specs = system_for(name, brief, write), tools_for(write, allow_bash)
    nudged = False
    try:
        for _ in range(MAX_ROUNDS):
            if cancel.is_set():
                report.error = "cancelled"
                break
            reply = _call(messages, system, specs, ticker, tag=name)
            if reply.calls:
                messages.append({"role": "assistant", "content": reply.text or None,
                                 "tool_calls": [{"id": c["id"], "type": "function",
                                                 "function": {"name": c["name"],
                                                              "arguments": c["arguments"] or "{}"}}
                                                for c in reply.calls]})
                for call in reply.calls:
                    if cancel.is_set():
                        break
                    result = execute(call["name"], call["arguments"], write,
                                     allow_bash if allow_bash is not None else write, ticker.writes)
                    messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
                continue
            if reply.text.strip():
                report.text = reply.text.strip()
                break
            if nudged:
                report.error = "the model replied with nothing"
                break
            nudged = True
            messages.append({"role": "user", "content":
                             "You called no tool and said nothing. Do the work now by calling a tool, or reply "
                             "with your report. If the task is done, say what you did and how you checked it."})
        else:
            report.text = report.text or "I stopped at the round limit before finishing."
    except Exception as e:
        report.error = f"{type(e).__name__}: {str(e)[:160]}"
    report.seconds, report.calls, report.writes = time.time() - started, ticker.calls, ticker.writes
    return report


# ----------------------------------------------------------------------------
# The task tool: one subagent, on demand
# ----------------------------------------------------------------------------

@tool("task", "Subagent",
      "Hand a self-contained piece of work to a subagent that starts with a clean context and returns a "
      "report. Use it for work one brief can describe completely: a sweep over many files, research, a test "
      "run, or a second opinion on a change. In approve and plan mode the subagent can only read; in auto "
      "mode it can also change files. Each subagent is a whole agent, so do small things yourself.",
      {"prompt": {"type": "string", "description": "The whole brief: the job, which files matter, what done "
                                                  "looks like. The subagent sees nothing else."},
       "role": {"type": "string", "description": "A short name, like researcher or test-runner."}},
      ["prompt"])
def tool_task(prompt, role="subagent"):
    name = re.sub(r"[^a-z0-9-]+", "-", str(role).strip().lower()).strip("-") or "subagent"
    report = run(name, str(prompt))
    if not report.ok:
        return (f"The subagent @{name} failed ({report.line()}). Do the work yourself, or try a smaller brief.\n\n"
                f"{report.text}".rstrip())
    return f"Report from @{name} ({report.line()}):\n\n{report.text}"


# ----------------------------------------------------------------------------
# /swarm: split, work in parallel, verify
# ----------------------------------------------------------------------------

PLAN = """You are splitting a job for a team of agents that work at the same time, in the same folder, and \
cannot see each other's conversations. Reply with JSON only: no prose, no code fence.

{"goal": "the job in one line",
 "workers": [{"name": "parser", "owns": "src/parser.py", "brief": "what this worker does, alone"}],
 "verify": "the command that decides whether the work is right, such as python3 -m unittest"}

Rules:
- {n} workers at most. Use fewer for a small job, and one if it doesn't really split.
- Workers run in parallel in one shared folder, so no two may own the same file. Give each its own files,
  package or question. If the pieces can't be separated, use one worker.
- A brief is all that worker will know. Name the files, the exact job, what not to touch, and what done
  looks like. Never write "as discussed", and never refer to a plan above: there is no plan above.
- Keep each brief under 120 words. Never tell a worker to wait for another worker.
- "verify" must be one command or a short check a person could run.

The job:
"""

VERIFY = """You are the verifier for a team of agents that just worked in {cwd}. You did not write any of \
this code and you owe it no loyalty: read it, run the tests, and say plainly whether it works.

The job: {task}
The check that was agreed: {verify}

Their reports are below. Check the work yourself rather than trusting the reports: read the files they
name, run the check, and look for what they missed.

Reply in this exact form, under 150 words, and nothing else:

VERDICT: ok
VERDICT: fix @name @othername — then what is wrong, file by file

Name every worker that has to fix something, and be specific: the file, what is wrong, and how you know."""


def _json(text):
    """The JSON object in a reply, tolerating a code fence or a sentence around it."""
    body = re.sub(r"^```[a-zA-Z]*|```$", "", (text or "").strip(), flags=re.M).strip()
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        found = json.loads(body[start:end + 1])
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def _slug(text, fallback=""):
    name = re.sub(r"[^a-z0-9]+", "-", str(text or "").strip().lower()).strip("-")
    return name[:24] or fallback


def plan_task(task, limit=MAX_WORKERS):
    """Ask the model to split the job. Returns (goal, [worker dicts], the check to run)."""
    ticker = Ticker()
    system = (f"You are the coordinator of a team of coding agents in {tidy_path(os.getcwd())}. "
              "You split work and judge it; you do not do it yourself.")
    if not writable():             # the split has to fit the tools the workers actually get
        system += (" Every worker is read-only here: it can read files and run commands that only look, but "
                   "it cannot create or change one. Split the job into reading, analysis and checks, and put "
                   "no file to create or edit in any brief.")
    messages = [{"role": "user", "content": PLAN.replace("{n}", str(limit)) + task}]
    found = _json(_call(messages, system, None, ticker, tag="swarm-plan").text)
    if found is None:               # one retry: a fence or a stray sentence around the JSON is a common slip
        messages += [{"role": "assistant", "content": "(not JSON)"},
                     {"role": "user", "content": "That was not a JSON object. Reply with the JSON only."}]
        found = _json(_call(messages, system, None, ticker, tag="swarm-plan-2").text) or {}
    workers, seen = [], set()
    for item in (found.get("workers") or [])[:limit]:
        if not isinstance(item, dict) or not str(item.get("brief") or "").strip():
            continue
        name = _slug(item.get("name"), f"worker-{len(workers) + 1}")
        while name in seen:
            name = f"{name}-{len(workers) + 1}"
        seen.add(name)
        workers.append({"name": name, "owns": str(item.get("owns") or "").strip(),
                        "brief": str(item.get("brief") or "").strip()})
    return str(found.get("goal") or task).strip(), workers, str(found.get("verify") or "").strip()


def say(line, colour=GREY):
    """A line under the spinner, without the spinner eating it."""
    spinner.stop()
    print(f"  {colour}{line}{RESET}")


def verdict_of(text):
    """(ok, the workers told to fix something, the verdict line) from a verifier reply."""
    match = re.search(r"VERDICT:\s*(.+)", text or "", re.I)
    first = (match.group(1) if match else (text or "").strip().split("\n")[0]).strip()
    ok = bool(re.match(r"ok\b", first, re.I)) and not re.search(r"\bfix\b", first, re.I)
    names = [] if ok else [n for n in (_slug(raw) for raw in re.findall(r"@([A-Za-z0-9_-]+)", first)) if n]
    return ok, names, first


def _parallel(workers, write, board, cancel, t0):
    """Run the workers at the same time. All printing happens here, on the main thread, so lines never
    interleave; a worker is silent until it reports."""
    reports, futures = [], {}
    pool = ThreadPoolExecutor(max_workers=min(len(workers), PARALLEL))
    try:
        for w in workers:
            say(f"    ▸ @{w['name']} started", DIM)
            futures[pool.submit(run, w["name"], w["brief"], "worker", write, write, "", cancel)] = w
        pending = set(futures)
        while pending:
            done, pending = wait(pending, timeout=0.3)
            for future in done:
                report = future.result()
                reports.append(report)
                board.post(report.name, "report", report.text or report.error or "(no report)")
                say(f"    {'✓' if report.ok else '✗'} @{report.name} · {report.line()}",
                    GREEN if report.ok else RED)
            spinner.start(f"Swarming · {len(pending)} still working", t0)
    except KeyboardInterrupt:
        cancel.set()
        raise
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    order = {w["name"]: i for i, w in enumerate(workers)}
    return sorted(reports, key=lambda r: order.get(r.name, 99))


def _collisions(reports, board=None):
    """Two workers changing one file is the failure a shared folder invites: say it out loud, and put it
    on the board so the verifier looks there first."""
    owners = {}
    for report in reports:
        for path in report.writes:
            owners.setdefault(path, set()).add(report.name)
    clashes = {p: n for p, n in owners.items() if len(n) > 1}
    if clashes:
        detail = "; ".join(f"{p} by {', '.join('@' + n for n in sorted(n))}" for p, n in clashes.items())
        say(f"    ⚠ Two workers changed the same file: {detail}", RED)
        if board is not None:
            board.post("swarm", "warning", f"Two workers changed the same file: {detail}. Check what survived.")
    return clashes


def _fix_round(workers, names, verdict, board, write, cancel, t0):
    """Send the verifier's complaint back to the workers it named. One round only: after that it's the
    user's call, not another lap of the same argument."""
    by_name = {w["name"]: w for w in workers}
    todo = [by_name[n] for n in names if n in by_name]
    if not todo:
        return
    say(f"    ↺ Sending it back to {', '.join('@' + w['name'] for w in todo)}", YELLOW)
    spinner.start("Fixing what the verifier found", t0)
    try:
        for w in todo:
            extra = (f"The verifier checked your work and found a problem:\n\n{verdict}\n\nFix what belongs to "
                     "you, then report again: what you changed and how you checked it.")
            report = run(w["name"], w["brief"], "worker", write, write, extra, cancel)
            board.post(report.name, "fix", report.text or report.error or "(no report)")
            say(f"    {'✓' if report.ok else '✗'} @{report.name} · {report.line()}",
                GREEN if report.ok else RED)
    finally:
        spinner.stop()


def _files(reports):
    paths = sorted({p for r in reports for p in r.writes})
    return ", ".join(paths[:20]) + (f" and {len(paths) - 20} more" if len(paths) > 20 else "")


def run_team(task, limit=MAX_WORKERS):
    """Split the job, run the workers in parallel, verify, hand problems back to their owner, and return a
    prompt for the main conversation: the board, for the coordinator to report on."""
    started, write = time.time(), writable()
    if not write:                  # before the split, not after: this changes what a sane split even is
        say(f"    {state.mode} mode: the workers can only read, so the split is analysis and checks. "
            "/auto lets them change files.", YELLOW)
    spinner.start("Splitting the work", started)
    try:
        goal, workers, verify = plan_task(task, limit)
    finally:
        spinner.stop()
    if not workers:
        goal = goal or task
        workers = [{"name": "solo", "owns": "", "brief": task}]
        say("The job didn't split cleanly, so one agent takes all of it.", YELLOW)
    say(f"◆ Swarm · {len(workers)} worker{'s' if len(workers) != 1 else ''} + verifier · {goal}", ACCENT)
    for w in workers:
        say(f"    @{w['name']}{' · ' + w['owns'] if w['owns'] else ''}", DIM)
    if write:
        say(f"    {len(workers)} agents use quota about {len(workers)}× faster than one conversation.", DIM)
    board, cancel = Board(), threading.Event()
    for w in workers:
        board.post(w["name"], "brief", w["brief"])
    reports, stopped = [], False
    spinner.start(f"Swarming · {len(workers)} agents", started)
    try:
        reports = _parallel(workers, write, board, cancel, started)
    except KeyboardInterrupt:
        stopped = True
        spinner.stop()
        say("Stopped. The board so far is below, and nothing is still running.", YELLOW)
    finally:
        spinner.stop()
    _collisions(reports, board)

    if not stopped:
        try:
            spinner.start("Verifying the work", started)
            try:
                verifier = run("verifier",
                               VERIFY.format(cwd=tidy_path(os.getcwd()), task=task,
                                             verify=verify or "(none given)") + "\n\n" + board.render(),
                               role="verifier", write=False, allow_bash=True, cancel=cancel)
            finally:
                spinner.stop()
            board.post("verifier", "verdict", verifier.text or verifier.error or "(no verdict)")
            if not verifier.ok:
                say(f"    @verifier · failed: {verifier.error}", RED)
            ok, fixers, verdict = verdict_of(verifier.text)
            if verifier.ok:
                say(f"    @verifier · {'ok, the work checks out' if ok else verdict[:max(width() - 20, 40)]}",
                    GREEN if ok else YELLOW)
                if not ok and fixers and write:
                    _fix_round(workers, fixers, verdict, board, write, cancel, started)
                elif not ok and fixers:      # a read-only worker can't act on a fix, so don't pay for the lap
                    say("    Nothing sent back: those workers are read-only here, so they can't fix it. "
                        "/auto lets them change files.", YELLOW)
                elif not ok:
                    say("    It named no worker, so nothing was sent back. Its notes are on the board.", DIM)
        except KeyboardInterrupt:
            spinner.stop()
            say("Stopped during verification. What the workers reported is below.", YELLOW)
    took = time.time() - started
    say(f"● Swarm {'stopped' if stopped else 'done'} in {took:.0f}s · "
        f"{len(reports)} report{'s' if len(reports) != 1 else ''} · {sum(r.calls for r in reports)} tool calls",
        ACCENT)
    return (f"A team of subagents just worked on this: {goal}. Their reports and the verifier's verdict are "
            "below. Report on it: what changed, what is verified, and what is still open or broken. Say plainly "
            "if something failed. Do not redo the work or re-run everything they already ran.\n\n"
            f"{board.render()}\n\nFiles changed: {_files(reports) or 'none'}\n")
