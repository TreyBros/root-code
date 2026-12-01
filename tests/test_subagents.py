"""Subagents and swarms: the task tool, the tool rules, the board, the split, and the verifier loop."""

import json
import os
import threading
import time
from unittest import mock

from rootcode import agent, subagents
from rootcode.settings import state
from rootcode.subagents import Board, Report, _collisions, _json, run, run_team, tools_for, verdict_of
from rootcode.tools import run_tool, specs

from .support import RootTest, openai_stream

PLAN = {"goal": "add a parser", "workers": [{"name": "parser", "owns": "src/parser.py",
                                             "brief": "Write src/parser.py that parses a line."}],
        "verify": "python3 -m unittest"}


class Subagent(RootTest):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(agent, "log_call")       # keep ~/.rootcode/log.jsonl out of it
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_subagent_works_with_its_own_context_and_reports_back(self):
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream("", [("c1", "write", json.dumps({"path": "out.txt", "content": "hi"}))]))
        server.add(200, openai_stream("Wrote out.txt with hi."))
        result = run_tool("task", json.dumps({"prompt": "write out.txt", "role": "Writer"}), 0)
        self.assertEqual(self.read("out.txt"), "hi")
        self.assertIn("Report from @writer", result)
        self.assertIn("Wrote out.txt with hi.", result)
        first = server.requests[0]["body"]
        self.assertEqual(first["messages"][0]["role"], "system")
        self.assertIn("write out.txt", first["messages"][0]["content"])
        self.assertNotIn("todo", [t["function"]["name"] for t in first["tools"]])
        self.assertNotIn("task", [t["function"]["name"] for t in first["tools"]])

    def test_approve_mode_subagents_read_but_never_write(self):
        server = self.use_server()
        state.mode = "approve"
        server.add(200, openai_stream("", [("c1", "write", json.dumps({"path": "no.txt", "content": "x"}))]))
        server.add(200, openai_stream("I would have written no.txt."))
        report = run("reader", "write no.txt")
        self.assertIn("read-only", server.requests[1]["body"]["messages"][-1]["content"])
        self.assertFalse(os.path.exists("no.txt"))
        self.assertEqual(report.writes, [])
        self.assertIn("can't change files", server.requests[0]["body"]["messages"][0]["content"])

    def test_a_bash_command_that_changes_things_is_refused_when_read_only(self):
        server = self.use_server()
        state.mode = "approve"
        server.add(200, openai_stream("", [("c1", "bash", json.dumps({"command": "rm -rf build"}))]))
        server.add(200, openai_stream("Couldn't clean the build folder."))
        run("cleaner", "clean the build folder")
        self.assertIn("only run commands that only look",
                      server.requests[1]["body"]["messages"][-1]["content"])

    def test_a_failing_worker_costs_one_agent_not_the_run(self):
        server = self.use_server()
        server.add(400, {"error": {"message": "no such model"}})   # 400 is not retried: a fast failure
        report = run("unlucky", "do something")
        self.assertFalse(report.ok)
        self.assertIn("ApiError", report.error)

    def test_a_silent_model_gets_one_nudge_then_gives_up(self):
        server = self.use_server()
        server.add(200, openai_stream(""))
        server.add(200, openai_stream(""))
        report = run("mute", "do something")
        self.assertEqual(report.error, "the model replied with nothing")
        self.assertEqual(len(server.requests), 2)


class Rules(RootTest):
    def test_tools_shrink_when_a_subagent_cannot_write(self):
        state.mode = "auto"
        self.assertIn("write", [t["name"] for t in tools_for(True)])
        self.assertNotIn("write", [t["name"] for t in tools_for(False)])
        self.assertNotIn("edit", [t["name"] for t in tools_for(False)])
        self.assertNotIn("bash", [t["name"] for t in tools_for(False)])
        names = [t["name"] for t in tools_for(False, allow_bash=True)]
        self.assertIn("bash", names)                  # the verifier may run the tests
        self.assertNotIn("write", names)

    def test_task_and_todo_are_never_offered_to_a_subagent(self):
        state.mode = "auto"
        names = [t["name"] for t in tools_for(True, True)]
        self.assertEqual([n for n in ("task", "todo") if n in names], [])
        self.assertIn("task", [t["name"] for t in specs()])   # the main conversation still has it

    def test_a_subagent_cannot_call_a_tool_it_was_not_offered(self):
        for name in ("todo", "task", "swarm"):
            self.assertIn("no tool named", subagents.execute(name, "{}", True))
        self.assertIn("not valid JSON", subagents.execute("read", "{oops", True))
        self.assertIn("Error: FileNotFoundError", subagents.execute("read", '{"path": "gone.txt"}', True))


class Board_and_json(RootTest):
    def test_the_board_keeps_every_post_in_order_and_caps_it(self):
        board = Board()
        board.post("a", "brief", "do a")
        board.post("b", "report", "x" * 5000)
        rendered = board.render()
        self.assertTrue(rendered.startswith("@a [brief]"))
        self.assertLess(len(rendered), 1200)
        self.assertIn("@b [report]", rendered)

    def test_json_survives_a_fence_and_a_sentence(self):
        self.assertEqual(_json('```json\n{"ok": 1}\n```'), {"ok": 1})
        self.assertEqual(_json('Here you go: {"ok": 2} — enjoy'), {"ok": 2})
        self.assertIsNone(_json("no json here"))
        self.assertIsNone(_json("[1, 2]"))

    def test_a_verdict_names_the_workers_that_must_fix_something(self):
        self.assertEqual(verdict_of("VERDICT: ok")[0], True)
        ok, names, _ = verdict_of("VERDICT: fix @parser @api-tests — a.py is wrong")
        self.assertFalse(ok)
        self.assertEqual(names, ["parser", "api-tests"])
        self.assertFalse(verdict_of("VERDICT: not ok, the tests fail")[0])


class Splitting(RootTest):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(agent, "log_call")
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_plan_is_parsed_tidied_and_capped(self):
        server = self.use_server()
        workers = [{"name": f"w{i}", "owns": f"f{i}.py", "brief": f"do {i}"} for i in range(9)]
        server.add(200, openai_stream(json.dumps({"goal": "big", "workers": workers, "verify": "pytest"})))
        goal, found, verify = subagents.plan_task("do a lot")
        self.assertEqual(goal, "big")
        self.assertEqual(len(found), subagents.MAX_WORKERS)
        self.assertEqual(verify, "pytest")

    def test_a_bad_reply_is_asked_once_more(self):
        server = self.use_server()
        server.add(200, openai_stream("Sure! Here is my plan, in prose."))
        server.add(200, openai_stream(json.dumps(PLAN)))
        goal, found, verify = subagents.plan_task("add a parser")
        self.assertEqual(goal, "add a parser")
        self.assertEqual([w["name"] for w in found], ["parser"])
        self.assertIn("not a JSON object", server.requests[1]["body"]["messages"][-1]["content"])

    def test_names_are_deduped_and_workers_without_a_brief_are_dropped(self):
        server = self.use_server()
        plan = {"goal": "g", "wrong": 1, "verify": "v", "workers": [
            {"name": "Same Name", "brief": "a"}, {"name": "same-name", "brief": "b"},
            {"name": "empty", "brief": "  "}, "not a dict"]}
        server.add(200, openai_stream(json.dumps(plan)))
        _, found, _ = subagents.plan_task("t")
        self.assertEqual([w["name"] for w in found], ["same-name", "same-name-2"])

    def test_the_split_is_told_which_tools_the_workers_really_get(self):
        server = self.use_server()
        state.mode = "approve"
        server.add(200, openai_stream(json.dumps(PLAN)))
        subagents.plan_task("add a parser")
        system = server.requests[0]["body"]["messages"][0]["content"]
        self.assertIn("Every worker is read-only here", system)
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream(json.dumps(PLAN)))
        subagents.plan_task("add a parser")
        self.assertNotIn("read-only", server.requests[0]["body"]["messages"][0]["content"])

    def test_a_job_that_does_not_split_runs_as_one_worker(self):
        server = self.use_server()
        state.mode = "approve"
        server.add(200, openai_stream(json.dumps({"goal": "one thing", "workers": [], "verify": ""})))
        server.add(200, openai_stream("Nothing to do."))
        server.add(200, openai_stream("VERDICT: ok"))
        prompt = run_team("is the build green?")
        self.assertIn("@solo", prompt)
        self.assertIn("didn't split", self.out.getvalue())


class Team(RootTest):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(agent, "log_call")
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_swarm_plans_works_verifies_and_reports(self):
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream(json.dumps(PLAN)))
        server.add(200, openai_stream("", [("c1", "write", json.dumps({"path": "src/parser.py",
                                                                       "content": "def parse(): pass"})),
                                          ]))
        server.add(200, openai_stream("Wrote src/parser.py and it parses a line."))
        server.add(200, openai_stream("VERDICT: ok"))
        prompt = run_team("add a parser")
        self.assertIn("A team of subagents just worked on this", prompt)
        self.assertIn("@parser [report]", prompt)
        self.assertIn("@verifier [verdict]", prompt)
        self.assertIn("Files changed: src/parser.py", prompt)
        self.assertIn("◆ Swarm · 1 worker + verifier", self.out.getvalue())
        self.assertIn("ok, the work checks out", self.out.getvalue())
        self.assertEqual(self.read("src/parser.py"), "def parse(): pass")
        verifier_call = server.requests[-1]["body"]
        self.assertNotIn("write", [t["function"]["name"] for t in verifier_call["tools"]])
        self.assertIn("src/parser.py", str(verifier_call["messages"]))

    def test_the_verifier_sends_problems_back_to_the_worker_it_names(self):
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream(json.dumps(PLAN)))
        server.add(200, openai_stream("Wrote a parser that returns nothing."))
        server.add(200, openai_stream("VERDICT: fix @parser — src/parser.py returns None"))
        server.add(200, openai_stream("Fixed: parse now returns the tokens."))
        prompt = run_team("add a parser")
        self.assertIn("@parser [fix]", prompt)
        self.assertIn("Fixed: parse now returns the tokens.", prompt)
        self.assertEqual(len(server.requests), 4)
        fix_brief = server.requests[3]["body"]["messages"][1]["content"]
        self.assertIn("the verifier checked your work", fix_brief.lower())

    def test_a_read_only_swarm_says_so_before_it_splits_and_skips_the_fix_round(self):
        server = self.use_server()
        state.mode = "approve"
        server.add(200, openai_stream(json.dumps(PLAN)))
        server.add(200, openai_stream("src/parser.py has no parser; I only read files."))
        server.add(200, openai_stream("VERDICT: fix @parser — src/parser.py doesn't exist"))
        prompt = run_team("add a parser")
        printed = self.out.getvalue()
        self.assertIn("the workers can only read", printed)
        self.assertLess(printed.index("the workers can only read"), printed.index("◆ Swarm"))
        self.assertIn("Nothing sent back", printed)
        self.assertEqual(len(server.requests), 3)      # split, worker, verifier: no fix lap
        self.assertFalse(os.path.exists("src/parser.py"))
        self.assertIn("@parser [report]", prompt)
        self.assertIn("@verifier [verdict]", prompt)

    def test_a_verifier_that_fails_still_leaves_a_report(self):
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream(json.dumps(PLAN)))
        server.add(200, openai_stream("Wrote the parser."))
        server.add(400, {"error": {"message": "no such model"}})
        prompt = run_team("add a parser")
        self.assertIn("@parser [report]", prompt)
        self.assertIn("failed", self.out.getvalue())
        self.assertIn("Wrote the parser.", prompt)

    def test_a_worker_that_fails_does_not_take_the_swarm_with_it(self):
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream(json.dumps(PLAN)))
        server.add(400, {"error": {"message": "no such model"}})
        server.add(200, openai_stream("VERDICT: ok"))
        prompt = run_team("add a parser")
        self.assertIn("@parser [report]\nApiError", prompt)
        self.assertIn("✗ @parser", self.out.getvalue())
        self.assertIn("1 report", self.out.getvalue())

    def test_workers_run_at_the_same_time(self):
        state.mode = "auto"
        seen, lock = [], threading.Lock()

        def fake_run(name, brief, role="worker", write=None, allow_bash=None, extra="", cancel=None):
            with lock:
                seen.append(name)
            time.sleep(0.3)
            report = Report(name, role, brief)
            report.text, report.seconds, report.writes = f"{name} did it", 0.3, [f"{name}.py"]
            return report

        workers = [{"name": n, "owns": f"{n}.py", "brief": f"work {n}"} for n in ("a", "b", "c")]
        started = time.time()
        with mock.patch.object(subagents, "run", side_effect=fake_run):
            reports = subagents._parallel(workers, True, Board(), threading.Event(), time.time())
        self.assertLess(time.time() - started, 0.75)          # not 0.9: they overlapped
        self.assertEqual([r.name for r in reports], ["a", "b", "c"])   # roster order, not finish order
        self.assertEqual(sorted(seen), ["a", "b", "c"])

    def test_two_workers_on_one_file_is_called_out(self):
        first, second = Report("a", "worker", "x"), Report("b", "worker", "y")
        first.writes, second.writes = ["src/app.py", "src/a.py"], ["src/app.py"]
        board = Board()
        clashes = _collisions([first, second], board)
        self.assertEqual(clashes, {"src/app.py": {"a", "b"}})
        self.assertIn("Two workers changed the same file", self.out.getvalue())
        self.assertIn("@swarm [warning]", board.render())


if __name__ == "__main__":
    import unittest
    unittest.main()
