"""The assistant changes the language: what it runs, says and asks."""

import json
import unittest
from unittest import mock

from nozaos_ai import actions


class LanguageTest(unittest.TestCase):
    def setUp(self):
        self.commands, self.code, self.error = [], 0, ""
        self.state = {"language": "vi", "formats": "vi_VN", "formats_follow": True, "pc": "en"}
        change = mock.patch.object(actions, "_run", self.run_command)
        change.start()
        self.addCleanup(change.stop)

    def run_command(self, command, timeout=15):
        self.commands.append(command)
        if command == ["nozaos-language", "get"]:
            return mock.Mock(returncode=0, stdout=json.dumps(self.state), stderr="")
        return mock.Mock(returncode=self.code, stdout="", stderr=self.error)

    def test_reading(self):
        self.state["formats"] = "en_US"
        self.assertEqual(actions.get_setting({"name": "language"})[0],
                         "The language is Vietnamese. Dates, times and numbers are written the English way.")

    def test_changing_can_be_undone_and_says_to_sign_out(self):
        # As the model asks for it: one more setting.
        said, undo = actions.set_setting({"name": "language", "value": "en"})
        self.assertIn(["nozaos-language", "set", "en"], self.commands)
        self.assertIn("now English (it was Vietnamese)", said)
        self.assertIn("signs out in the start menu", said.detail)
        self.assertEqual(undo, {"action": "set_setting", "arguments": {"name": "language", "value": "vi"}})

    def test_the_login_screen_is_mentioned_only_when_it_differs(self):
        self.assertNotIn("login screen", actions.set_language({"what": "language", "value": "en"})[0].detail)
        self.assertIn("login screen", actions.set_language({"what": "language", "value": "vi"})[0].detail)

    def test_each_part_has_its_command(self):
        for part, command in (("language", "set"), ("formats", "set-formats")):
            actions.set_setting({"name": part, "value": "vi"})
            self.assertEqual(self.commands[-1], ["nozaos-language", command, "vi"])

    def test_nothing_to_undo_when_nothing_changed_or_it_was_another_language(self):
        self.assertIsNone(actions.set_language({"what": "language", "value": "vi"})[1])
        self.state["formats"] = "de_DE"
        self.assertIsNone(actions.set_language({"what": "formats", "value": "vi"})[1])

    def test_a_failure_is_said(self):
        self.code, self.error = 1, "no such file"
        with self.assertRaisesRegex(actions.ActionError, "no such file"):
            actions.set_language({"what": "language", "value": "en"})

    def test_other_languages_and_parts_are_refused(self):
        for arguments in ({"what": "language", "value": "fr"}, {"what": "keyboard", "value": "en"}):
            for function in (actions.set_language, actions.ask_set_language):
                with self.assertRaises(actions.ActionError):
                    function(arguments)

    def test_the_question_names_the_language(self):
        for part in actions.LANGUAGE_PARTS:
            title, detail = actions.ask_set_setting({"name": part, "value": "vi"})
            self.assertIn("Vietnamese", title)
            self.assertTrue(detail)


class SettingsWindowTest(unittest.TestCase):
    def open(self, is_open):
        commands = []

        def run(command, timeout=15):
            commands.append(command)
            if command[2] == "status":
                return mock.Mock(returncode=0 if is_open else 1, stdout="")
            return mock.Mock(returncode=0, stdout=json.dumps({"data": [[["1_a", "Settings help", ""], ["0_b", "AI — Settings", ""]]]}))

        with mock.patch.object(actions, "_run", run), mock.patch.object(actions, "_start") as start, \
                mock.patch.object(actions, "_entry", lambda path: {"Name": "Settings"}):
            actions.open_settings_page({"page": "language_and_region"})
        start.assert_called_once_with(["systemsettings", "kcm_nozaos_language"])
        return commands

    def test_an_open_window_comes_forward(self):
        self.assertEqual(self.open(True)[-1][-3:], ["ss", "0_b", ""])

    def test_a_new_window_is_left_alone(self):
        self.assertEqual(len(self.open(False)), 1)


if __name__ == "__main__":
    unittest.main()
