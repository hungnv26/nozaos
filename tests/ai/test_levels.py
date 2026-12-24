"""The level of control: where it is read from, how it is changed, and what
each level lets through the permission broker."""

import json
import os
import pathlib
import subprocess
import unittest
from unittest import mock

import support

from nozaos_ai import actions, broker, config, levels
from nozaos_ai.broker import Broker
from nozaos_ai.history import History

REPO = support.REPO
SCRIPT = REPO / "system_files" / "usr" / "libexec" / "nozaos-ai-level"
LOWER = REPO / "system_files" / "usr" / "libexec" / "nozaos-ai-level-lower"


class ReadingTheLevel(support.CoreTestCase):
    def file(self):
        return pathlib.Path(os.environ["NOZAOS_AI_LEVEL_DIR"]) / str(os.getuid())

    def test_nobody_has_set_one(self):
        self.assertEqual(levels.current(), 2)

    def test_each_level_is_read(self):
        for level in (1, 2, 3, 4):
            support.set_level(level)
            self.assertEqual(levels.current(), level)

    def test_a_file_that_makes_no_sense_is_never_more_than_the_default(self):
        for text in ("", "5", "0", "-1", "4x", "full", "44", "3.9", "\n"):
            support.set_level(text)
            self.assertEqual(levels.current(), 2, repr(text))

    def test_the_switch_of_one_day_becomes_level_1(self):
        folder = config.config_dir()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "settings.json").write_text(json.dumps({"ask_before_changes": True}))
        self.assertEqual(levels.current(), 1)
        (folder / "settings.json").write_text(json.dumps({"ask_before_changes": False}))
        self.assertEqual(levels.current(), 2)
        # Once a level is set, the old switch says nothing.
        (folder / "settings.json").write_text(json.dumps({"ask_before_changes": True}))
        support.set_level(3)
        self.assertEqual(levels.current(), 3)

    def test_saving_settings_does_not_lose_the_switch_of_one_day(self):
        folder = config.config_dir()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "settings.json").write_text(json.dumps({"ask_before_changes": True, "keep_notes": True}))
        _settings, problem = config.update({"keep_notes": False})
        self.assertFalse(problem)
        self.assertEqual(levels.current(), 1, "still asked before every change")

    def test_the_level_is_not_a_setting(self):
        self.assertNotIn("level", config.DEFAULTS)
        self.assertNotIn("ask_before_changes", config.DEFAULTS)
        _settings, problem = config.update({"level": 4})
        self.assertTrue(problem)

    def test_anything_odd_passed_around_is_the_default(self):
        for value in (None, "", "x", 0, 5, -3, [], "4x", "four"):
            self.assertIn(levels.clamp(value), (2,), repr(value))
        for value in (1, 2, 3, 4, "1", "4"):
            self.assertEqual(levels.clamp(value), int(value))

    def test_every_level_has_a_name_and_a_line(self):
        self.assertEqual(set(levels.names()), {1, 2, 3, 4})
        self.assertEqual(set(levels.about()), {1, 2, 3, 4})


class ChangingTheLevel(support.CoreTestCase):
    def run_change(self, wanted, returncode=0, writes=True):
        """What levels.change() runs, with the system's helper played by a
        stand-in that writes the level when it is allowed to."""
        commands = []

        def stand_in(command, **_options):
            commands.append(command)
            if returncode == 0 and writes:
                support.set_level(command[-1])
            return subprocess.CompletedProcess(command, returncode, "", "")

        with mock.patch.object(levels.subprocess, "run", stand_in):
            answer = levels.change(wanted)
        return answer, commands

    def test_going_up_asks_for_the_password(self):
        for start, wanted in ((2, 3), (2, 4), (3, 4), (1, 4)):
            support.set_level(start)
            (done, _message), commands = self.run_change(wanted)
            self.assertTrue(done)
            self.assertEqual(commands, [["pkexec", levels.RAISE, "raise", str(wanted)]], (start, wanted))

    def test_going_down_and_between_1_and_2_does_not(self):
        for start, wanted in ((4, 3), (4, 1), (3, 2), (2, 1), (1, 2)):
            support.set_level(start)
            (done, _message), commands = self.run_change(wanted)
            self.assertTrue(done)
            self.assertEqual(commands, [["pkexec", levels.LOWER, str(wanted)]], (start, wanted))

    def test_the_same_level_runs_nothing(self):
        support.set_level(3)
        (done, _message), commands = self.run_change(3)
        self.assertTrue(done)
        self.assertEqual(commands, [])

    def test_no_password_no_change(self):
        (done, message), _commands = self.run_change(4, returncode=126)
        self.assertFalse(done)
        self.assertIn("password", message)
        self.assertEqual(levels.current(), 2)

    def test_a_helper_that_says_yes_but_wrote_nothing_is_not_believed(self):
        (done, _message), _commands = self.run_change(4, writes=False)
        self.assertFalse(done)
        self.assertEqual(levels.current(), 2)

    def test_what_is_not_a_level_is_refused_before_anything_runs(self):
        for wanted in (0, 5, "4", None, True, 2.0, -1):
            (done, _message), commands = self.run_change(wanted)
            self.assertFalse(done, repr(wanted))
            self.assertEqual(commands, [], repr(wanted))


class WhatEachLevelLetsThrough(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.asked = []
        self.broker = Broker(History(":memory:"), lambda title, detail, kind: self.asked.append(kind) or "no")

    def settings(self, level):
        return {"allow_actions": True, "share_checkups": True, "level": level}

    def test_which_actions_wait_for_a_yes(self):
        small = actions.ACTIONS["set_setting"]
        change = actions.ACTIONS["install_updates"]
        admin = actions.ACTIONS["restart_service"]
        read = actions.ACTIONS["find_files"]
        expected = {
            1: (True, True, True),
            2: (False, True, True),
            3: (False, False, False),
            4: (False, False, False),
        }
        for level, wanted in expected.items():
            got = tuple(broker.needs_a_yes(action, self.settings(level)) for action in (small, change, admin))
            self.assertEqual(got, wanted, level)
            self.assertFalse(broker.needs_a_yes(read, self.settings(level)))

    def test_a_level_that_makes_no_sense_asks_as_level_2_does(self):
        change = actions.ACTIONS["install_updates"]
        for level in (None, "full", 9, 0, -1):
            self.assertTrue(broker.needs_a_yes(change, {"level": level}), repr(level))

    def test_at_level_3_an_update_and_a_service_run_without_a_question(self):
        for name, arguments in (("install_updates", {}), ("restart_service", {"name": "cups"})):
            work = mock.Mock(return_value=("Done", None))
            with mock.patch.dict(actions.ACTIONS[name], {"run": work}):
                self.assertEqual(self.broker.execute(name, dict(arguments), self.settings(3)), "Done")
            work.assert_called_once()
        self.assertEqual(self.asked, [])

    def test_at_level_3_a_bad_value_is_still_refused(self):
        work = mock.Mock(return_value=("Done", None))
        with mock.patch.dict(actions.ACTIONS["restart_service"], {"run": work}):
            answer = self.broker.execute("restart_service", {"name": "sshd"}, self.settings(3))
        self.assertTrue(answer.startswith("Refused"), answer)
        work.assert_not_called()

    def test_an_action_of_a_higher_level_does_not_exist_below_it(self):
        work = mock.Mock(return_value=("Done", None))
        only_at_4 = actions._action("change", "Something only full control has.", {}, work,
                                    ask=lambda _arguments: ("Do it?", ""), level=4)
        with mock.patch.dict(actions.ACTIONS, {"only_at_4": only_at_4}):
            for level in (1, 2, 3):
                self.assertNotIn("only_at_4", self.broker.offered(self.settings(level)))
                answer = self.broker.execute("only_at_4", {}, self.settings(level))
                self.assertTrue(answer.startswith("Refused"), answer)
            work.assert_not_called()
            self.assertIn("only_at_4", self.broker.offered(self.settings(4)))
            self.assertEqual(self.broker.execute("only_at_4", {}, self.settings(4)), "Done")
        self.assertEqual(self.asked, [])

    def test_the_nine_actions_exist_at_every_level(self):
        nine = ["run_checkup", "read_skill", "find_files", "get_setting", "open_app", "open_settings_page",
                "set_setting", "install_updates", "restart_service"]
        for level in (1, 2, 3, 4):
            offered = self.broker.offered(self.settings(level))
            for name in nine:
                self.assertIn(name, offered, (level, name))

    def test_switching_actions_off_wins_over_any_level(self):
        for level in (1, 2, 3, 4):
            self.assertEqual(self.broker.offered({"allow_actions": False, "level": level}), [])


class TheSystemsHelper(unittest.TestCase):
    """The script that writes the level. Its checks that need no
    administrator rights: what it refuses, and what it reads."""

    def run_script(self, *arguments, script=SCRIPT, environment=None):
        return subprocess.run(["bash", str(script), *arguments], capture_output=True, text=True, timeout=20,
                              env={"PATH": os.environ["PATH"], **(environment or {})}, check=False)

    def test_reading_a_level_nobody_set_gives_2(self):
        done = self.run_script("get", "4000000000")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "2"))

    def test_someone_who_does_not_exist_is_at_2(self):
        done = self.run_script("get", "no-such-person-here")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "2"))

    def test_what_is_not_a_level_is_refused(self):
        for arguments in (("raise", "5"), ("raise", "0"), ("raise", "4; id"), ("raise",), ("raise", "3", "4"),
                          ("lower", "x"), ("set", "4"), ()):
            done = self.run_script(*arguments, environment={"PKEXEC_UID": "1000"})
            self.assertEqual(done.returncode, 2, arguments)

    @unittest.skipIf(os.geteuid() == 0, "as an administrator it would write")
    def test_without_administrator_rights_nothing_is_written(self):
        for verb in ("raise", "lower"):
            done = self.run_script(verb, "1", environment={"PKEXEC_UID": "1000"})
            self.assertEqual(done.returncode, 2, verb)
            self.assertIn("administrator", done.stderr)

    def test_the_lower_script_only_lowers(self):
        text = LOWER.read_text()
        self.assertIn('exec /usr/libexec/nozaos-ai-level lower "$1"', text)
        self.assertNotIn("raise", text.replace("cannot\n# raise", "").replace("raise the level", ""))


if __name__ == "__main__":
    unittest.main()
