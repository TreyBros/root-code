"""Packs: discovery, switching, and what a pack hides from the model."""

import os
import sys
from unittest import mock

from rootcode import commands, packs, skills
from rootcode.agent import system_prompt
from rootcode.commands import COMMANDS, Context, refresh, run
from rootcode.screen import banner
from rootcode.settings import CONFIG, state, task_args

from .support import RootTest

PACK = """---
name: finance
title: Root Finance
description: Business finance and accounting.
---
You are a finance expert. Validate the books before reporting them.
"""
SKILL = "---\nname: {name}\ndescription: {about}\n---\nDo the thing.\n"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Discovery(RootTest):
    def make_pack(self, name="finance", root=".root/packs", title="Root Finance", broken=False):
        folder = os.path.join(root, name)
        self.write(os.path.join(folder, "PACK.md"),
                   PACK.replace("finance", name).replace("Root Finance", title))
        if not broken:
            self.write(os.path.join(folder, "skills", "books", "SKILL.md"),
                       SKILL.format(name="books", about="Keep the books."))
            self.write(os.path.join(folder, "commands", "books.md"), "Do the books. $ARGUMENTS")
        return folder

    def test_find_reads_the_brief(self):
        self.make_pack()
        found = packs.find()
        self.assertEqual([p.name for p in found], ["finance"])
        pack = found[0]
        self.assertEqual((pack.title, pack.description), ("Root Finance", "Business finance and accounting."))
        self.assertIn("You are a finance expert", pack.brief)
        self.assertEqual(packs.get("FINANCE").name, "finance")
        self.assertIsNone(packs.get("nope"))

    def test_project_pack_shadows_a_user_pack_of_the_same_name(self):
        home = os.path.expanduser("~/.rootcode/packs/dup")
        self.write(os.path.join(home, "PACK.md"), PACK.replace("Root Finance", "User Copy"))
        self.addCleanup(self.remove, home)
        self.make_pack(name="dup", title="Project Copy")
        self.assertEqual([p.title for p in packs.find() if p.name == "dup"], ["Project Copy"])

    def remove(self, path):
        for folder, _, names in os.walk(path, topdown=False):
            for name in names:
                os.remove(os.path.join(folder, name))
            os.rmdir(folder)

    def test_no_pack_means_no_brief_and_the_general_identity(self):
        self.assertNotIn("Mode:", system_prompt())
        self.assertIn("You are Root, a general coding harness", system_prompt())


class PackTest(RootTest):
    def setUp(self):
        super().setUp()
        Discovery.make_pack(self)
        self.messages = [{"role": "user", "content": "hi"}]
        self.ctx = Context(self.messages, mock.Mock(id=7), mock.Mock())
        refresh()

    def tearDown(self):
        state.pack = None
        CONFIG.pop("pack", None)
        refresh()
        super().tearDown()


class Switching(PackTest):
    def test_switch_on_persists_and_off_clears(self):
        with mock.patch.object(packs, "save_config"):
            pack, message = packs.switch("finance")
            self.assertEqual((state.pack, CONFIG["pack"]), ("finance", "finance"))
            self.assertIn("Root Finance", message)
            pack, message = packs.switch("general")
            self.assertIsNone(pack)
            self.assertEqual((state.pack, CONFIG["pack"]), (None, None))
            self.assertIn("General mode", message)

    def test_pack_flag_does_not_persist(self):
        with mock.patch.object(packs, "save_config") as save:
            packs.switch("finance", persist=False)
        self.assertEqual(state.pack, "finance")
        self.assertNotIn("pack", CONFIG)
        save.assert_not_called()

    def test_unknown_name_lists_what_is_available(self):
        with mock.patch.object(packs, "save_config"):
            pack, message = packs.switch("nope")
        self.assertIsNone(pack)
        self.assertIn("No pack named nope", message)
        self.assertIn("finance", message)

    def test_pack_command_switches_and_starts_a_fresh_conversation(self):
        with mock.patch.object(packs, "save_config"):
            self.assertIsNone(run(self.ctx, "/finance"))
        self.assertEqual(state.pack, "finance")
        self.assertEqual(self.messages, [])
        self.assertIn("Root Finance", self.out.getvalue())
        self.assertIn("new conversation", self.out.getvalue())

    def test_general_goes_back(self):
        with mock.patch.object(packs, "save_config"):
            run(self.ctx, "/finance")
            run(self.ctx, "/general")
        self.assertIsNone(state.pack)
        self.assertIn("General mode", self.out.getvalue())

    def test_pack_lists_the_modes_and_marks_the_active_one(self):
        with mock.patch.object(packs, "save_config"):
            run(self.ctx, "/finance")
            run(self.ctx, "/pack")
        out = self.out.getvalue()
        self.assertIn("◆ finance", out)                       # the active one
        self.assertIn("/pack general", out)

    def test_bad_name_in_a_command_does_not_wipe_the_conversation(self):
        run(self.ctx, "/pack nope")
        self.assertEqual(self.messages, [{"role": "user", "content": "hi"}])
        self.assertIn("No pack named nope", self.out.getvalue())


class WhatAPackHides(PackTest):
    def test_only_the_pack_skills_and_the_project_skills_are_visible(self):
        self.write(".root/skills/local/SKILL.md", SKILL.format(name="local", about="This repo's rules."))
        user = os.path.expanduser("~/.claude/skills/zz-root-test/SKILL.md")
        self.write(user, SKILL.format(name="zz-root-test", about="A coding skill."))
        self.addCleanup(os.remove, user)
        with mock.patch.object(packs, "save_config"):
            packs.switch("finance")
        names = {s.name for s in skills.find()}
        self.assertEqual(names, {"books", "local"})
        self.assertIn("You are Root, in Root Finance mode", system_prompt())
        self.assertIn("Validate the books", system_prompt())      # the brief is in the prompt
        self.assertNotIn("A coding skill.", system_prompt())
        with mock.patch.object(packs, "save_config"):
            packs.switch("general")
        self.assertIn("zz-root-test", {s.name for s in skills.find()})

    def test_commands_swap_and_come_back(self):
        self.assertNotIn("/books", COMMANDS)                    # a general-mode command list has no /books
        with mock.patch.object(packs, "save_config"):
            packs.switch("finance")
            refresh()
        self.assertIn("/books", COMMANDS)
        self.assertIn("/finance", COMMANDS)                     # the alias stays, the season changes
        self.assertEqual(run(self.ctx, "/books q3"), "Do the books. q3")
        with mock.patch.object(packs, "save_config"):
            packs.switch("general")
            refresh()
        self.assertNotIn("/books", COMMANDS)

    def test_markdown_commands_from_other_modes_do_not_linger(self):
        self.write(".root/commands/keep.md", "Project command.")
        with mock.patch.object(packs, "save_config"):
            packs.switch("finance")
            refresh()
        self.assertIn("/keep", COMMANDS)                        # this project's own commands survive
        with mock.patch.object(packs, "save_config"):
            packs.switch("general")
            refresh()
        self.assertIn("/keep", COMMANDS)
        self.assertNotIn("/books", COMMANDS)

    def test_banner_names_the_mode(self):
        banner()
        self.assertIn("lightweight specialized harness", self.out.getvalue())
        with mock.patch.object(packs, "save_config"):
            packs.switch("finance")
        self.out.seek(0)
        self.out.truncate()
        banner()
        self.assertIn("ROOT FINANCE", self.out.getvalue())


class Flags(RootTest):
    def test_the_prompt_is_not_confused_with_a_flag_value(self):
        argv = ["rootcode", "--pack=finance", "-p", "/runway cash.csv --cash 184000"]
        self.assertEqual(task_args(argv), ["/runway cash.csv --cash 184000"])
        self.assertEqual(task_args(["rootcode", "--pack", "finance", "hello"]), ["hello"])
        self.assertEqual(task_args(["rootcode", "-c", "fix", "the", "tests"]), ["fix", "the", "tests"])
        self.assertEqual(task_args(["rootcode", "--model=x/y", "explain"]), ["explain"])

    def test_flag_accepts_both_forms(self):
        from rootcode.settings import flag
        with mock.patch.object(sys, "argv", ["rootcode", "--pack=finance"]):
            self.assertEqual(flag("pack"), "finance")
        with mock.patch.object(sys, "argv", ["rootcode", "--pack", "legal"]):
            self.assertEqual(flag("pack"), "legal")
        with mock.patch.object(sys, "argv", ["rootcode"]):
            self.assertIsNone(flag("pack"))


class ThePacksInTheRepo(RootTest):
    """The content that ships has to parse: every pack, skill and command."""

    def test_every_pack_has_a_brief_skills_and_commands(self):
        root = os.path.join(REPO, "packs")
        names = sorted(d for d in os.listdir(root) if os.path.isfile(os.path.join(root, d, "PACK.md")))
        self.assertGreaterEqual(len(names), 5)
        for name in names:
            path = os.path.join(root, name)
            meta, brief = skills.frontmatter(self.read(os.path.join(path, "PACK.md")))
            self.assertEqual(meta["name"], name)
            self.assertTrue(meta["title"] and meta["description"], name)
            self.assertLessEqual(len(brief.strip().splitlines()), 22, f"{name}: the brief goes in the prompt")
            skills_dir = os.path.join(path, "skills")
            found = sorted(os.listdir(skills_dir))
            self.assertGreaterEqual(len(found), 3, name)
            for skill in found:
                skill_path = os.path.join(skills_dir, skill, "SKILL.md")
                smeta, _ = skills.frontmatter(self.read(skill_path))
                self.assertTrue(smeta.get("name") and smeta.get("description"), skill_path)
                self.assertGreater(len(smeta["description"]), 40, f"{skill}: too vague to trigger on")
                for entry in os.listdir(os.path.join(skills_dir, skill)):
                    if entry.endswith(".py"):
                        compile(self.read(os.path.join(skills_dir, skill, entry)),
                                entry, "exec")
            for entry in os.listdir(os.path.join(path, "commands")):
                self.assertTrue(entry.endswith(".md"), entry)
                self.assertGreater(len(self.read(os.path.join(path, "commands", entry)).split()), 15, entry)


if __name__ == "__main__":
    import unittest
    unittest.main()
