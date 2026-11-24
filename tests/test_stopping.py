"""esc pauses a turn, esc esc stops it, and a stopped command takes everything it started with it."""

import json
import os
import signal
import threading
import time
from unittest import mock

from rootcode import agent, cli, editor
from rootcode.editor import Keys
from rootcode.settings import state
from rootcode.tools import TOOLS, tool, tool_bash

from .support import RootTest, openai_stream


class Escape(RootTest):
    def test_esc_stops_the_model_at_once_but_lets_a_command_finish(self):
        keys = Keys(None)
        with mock.patch.object(editor.signal, "pthread_kill") as interrupt:
            keys.escape()                       # no turn running: nothing happens
            interrupt.assert_not_called()
            state.working = "model"
            keys.escape()
            self.assertEqual(state.stop, "pause")
            interrupt.assert_called_once()
            keys.escape()                       # only ever one interrupt per turn
            interrupt.assert_called_once()

    def test_esc_during_a_command_pauses_after_it_and_esc_again_kills_it(self):
        keys, state.working = Keys(None), "tool"
        with mock.patch.object(editor.signal, "pthread_kill") as interrupt:
            keys.escape()
            self.assertEqual(state.stop, "pause")
            interrupt.assert_not_called()
            keys.escape()
            self.assertEqual(state.stop, "kill")
            interrupt.assert_called_once()


class Turns(RootTest):
    def setUp(self):
        super().setUp()
        state.keys = mock.Mock()

    def test_a_paused_turn_keeps_the_conversation_and_enter_carries_on(self):
        def pressed_esc(*args, **kwargs):
            state.stop = "pause"
            raise KeyboardInterrupt
        messages = []
        with mock.patch.object(agent, "call_model", side_effect=pressed_esc):
            cli.turn(messages, "fix the bug")
        self.assertIn("Paused", self.out.getvalue())
        self.assertEqual(messages, [{"role": "user", "content": "fix the bug"}])
        self.assertTrue(state.resumable)
        self.assertEqual((state.stop, state.working), (None, None))

    def test_pause_lets_the_running_tool_finish_and_skips_the_rest(self):
        @tool("step", "Step", "x", {})
        def step():
            state.stop = "pause"                # esc pressed while this ran
            return "step done"
        self.addCleanup(TOOLS.pop, "step")
        server = self.use_server()
        state.mode = "auto"
        server.add(200, openai_stream("", [("c1", "step", "{}"), ("c2", "write", json.dumps({"path": "a", "content": "x"}))]))
        messages = [{"role": "user", "content": "go"}]
        agent.run_turn(messages)
        self.assertEqual(len(server.requests), 1)          # the model was not called again
        self.assertEqual(messages[2]["content"], "step done")
        self.assertIn("paused before this ran", messages[3]["content"])
        self.assertFalse(os.path.exists("a"))
        self.assertIn("Paused", self.out.getvalue())


class Kill(RootTest):
    def test_killing_a_command_also_kills_what_it_started(self):
        main = threading.main_thread().ident
        threading.Timer(0.5, signal.pthread_kill, (main, signal.SIGINT)).start()
        started = time.time()
        with self.assertRaises(KeyboardInterrupt):
            tool_bash("sh -c 'echo $$ > child; sleep 30' & sleep 30")
        self.assertLess(time.time() - started, 5)
        child = int(self.read("child"))
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(child, 0)


if __name__ == "__main__":
    import unittest
    unittest.main()
