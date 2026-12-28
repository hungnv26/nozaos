"""The ways into the assistant from outside its panel (change plan, section
15): requests to open the panel, and the notices that offer help."""

import json
import unittest
from unittest import mock

import support

from nozaos_ai import checkups, config, notices, panel, provider


class Requests(support.CoreTestCase):
    def test_only_known_parts_are_kept(self):
        self.assertEqual(panel.clean({"ask": " hello\n there ", "other": "x", "fill": 3}), {"ask": "hello there"})
        self.assertEqual(panel.clean("ask"), {})
        self.assertEqual(panel.clean({"ask": "   "}), {})

    def test_text_is_cut_and_made_one_line(self):
        cleaned = panel.clean({"about": "a\x00b\x1b[31m" + "x" * 5000})
        self.assertEqual(len(cleaned["about"]), panel.LIMITS["about"])
        self.assertNotIn("\x1b", cleaned["about"])

    def test_only_a_real_checkup_is_passed_on(self):
        self.assertEqual(panel.clean({"checkup": "disk"}), {"checkup": "disk"})
        self.assertEqual(panel.clean({"checkup": "rm -rf"}), {})

    def test_a_link_never_asks_at_once(self):
        """A link can come from a web page; what it says only fills the field."""
        request = panel.from_link("nozaos-ask:?ask=delete%20my%20files")
        self.assertEqual(request, {"fill": "delete my files"})
        self.assertNotIn("ask", panel.from_link("nozaos-ask:?ask=a&fill=b"))

    def test_a_link_can_name_a_settings_page(self):
        request = panel.from_link("nozaos-ask:?page=NozaOS%20Update")
        self.assertIn("NozaOS Update", request["about"])
        self.assertEqual(list(request), ["about"])

    def test_another_kind_of_link_is_nothing(self):
        self.assertEqual(panel.from_link("https://example.com/?ask=x"), {})
        self.assertEqual(panel.from_link(""), {})

    def test_words_of_the_command(self):
        self.assertEqual(panel.from_words([]), {})
        self.assertEqual(panel.from_words(["ask", "why", "slow"]), {"ask": "why slow"})
        self.assertEqual(panel.from_words(["checkup", "disk"]), {"checkup": "disk"})
        self.assertEqual(panel.from_words(["link", ""]), {})
        self.assertEqual(panel.from_words(["link"]), {})
        self.assertIsNone(panel.from_words(["ask"]))
        self.assertIsNone(panel.from_words(["something", "else"]))

    def test_a_file_is_told_by_name_and_folder(self):
        about = panel.from_words(["file", "/home/somebody/Documents/report.pdf"])["about"]
        self.assertIn("report.pdf", about)
        self.assertIn("/home/somebody/Documents", about)


class TheBox(unittest.TestCase):
    """The "Ask NozaOS…" box on the taskbar (AskBox.qml). Seen on a real PC on
    2026-12-29: asked and answered, and the panel never showed."""

    def test_the_panel_opens_after_the_keyboard_was_given_back(self):
        text = (support.REPO / "system_files/usr/share/plasma/plasmoids/org.nozaos.assistant/contents/ui/AskBox.qml").read_text(encoding="utf-8")
        submit = text.partition("function submit() {")[2].partition("\n    }\n")[0]
        self.assertLess(submit.index("release()"), submit.index("opening.restart()"))
        self.assertNotIn("expanded", submit)
        self.assertNotIn("handle(", submit)
        timer = text.partition("id: opening")[2].partition("\n    }\n")[0]
        self.assertIn("box.assistant.handle(", timer)


class TheSpokenQuestion(unittest.TestCase):
    """What the chat window does with spoken words (main.qml); the rest of a
    correction is Core.correct (test_correct.py)."""

    def setUp(self):
        text = (support.REPO / "system_files/usr/share/plasma/plasmoids/org.nozaos.assistant/contents/ui/main.qml").read_text(encoding="utf-8")
        self.function = lambda name: text.partition(f"    function {name}(")[2].partition("\n    }\n")[0]

    def test_words_the_recogniser_doubted_are_not_sent_by_themselves(self):
        self.assertIn("if (speech.send === true && reply.sure !== false) {", self.function("talkEnd"))

    def test_the_wrong_answer_is_stopped_at_once(self):
        correct = self.function("correct")
        self.assertLess(correct.index("stop()"), correct.index("draft = spokenText"))
        # Nothing is asked before the person has given the right words.
        self.assertNotIn("startAnswer", correct)

    def test_the_right_words_go_with_the_number_of_the_wrong_answer(self):
        send = self.function("send")
        self.assertIn('startAnswer("Correct", () => [wrong, conversation, whole], null)', send)
        self.assertLess(send.index("const wrong = correcting ? lastRequest : null"), send.index("correcting = false"))


class FirstModel(unittest.TestCase):
    def test_the_newest_of_the_first_family_that_is_there(self):
        names = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]
        self.assertEqual(provider.starter("https://api.anthropic.com/v1", names), "claude-sonnet-5-6")
        self.assertEqual(provider.starter("https://api.anthropic.com/v1", ["claude-opus-5"]), "claude-opus-5")

    def test_nothing_to_go_by(self):
        self.assertEqual(provider.starter("https://openrouter.ai/api/v1", ["a/b", "c/d"]), "")
        self.assertEqual(provider.starter("https://api.openai.com/v1", ["text-embedding-3"]), "")
        self.assertEqual(provider.starter("", []), "")


def results(disk=None, crashes=None, waiting=""):
    """Stand-ins for the three check-ups."""
    def run(name):
        if name == "disk":
            return {"findings": disk or [checkups.finding(checkups.OK, "plenty")], "facts": {}}
        if name == "crashes":
            return {"findings": crashes or [checkups.finding(checkups.OK, "none")], "facts": {}}
        return {"findings": [], "facts": {"version_waiting_for_restart": waiting}}
    return run


FULL = [checkups.finding(checkups.PROBLEM, "The disk is almost full: 3 GB free of 233 GB.")]
CRASHING = [checkups.finding(checkups.NOTE, "one"), checkups.finding(checkups.PROBLEM, "example crashed 4 times")]
NOW = 2_000_000_000


class Notices(support.CoreTestCase):
    def test_they_are_on_to_begin_with_and_can_be_switched_off(self):
        self.assertIs(config.DEFAULTS["notices"], True)
        config.update({"notices": False})
        self.assertEqual(notices.run(pretend="disk", dry_run=True), "Notices are switched off.")

    def test_a_healthy_pc_gets_no_notice(self):
        state = notices.load()
        self.assertEqual(notices.look(state, NOW, results()), [])

    def test_a_full_disk_comes_before_a_crashing_app(self):
        found = notices.look(notices.load(), NOW, results(disk=FULL, crashes=CRASHING))
        self.assertEqual([item["subject"] for item in found], ["disk", "crashes"])
        self.assertIn("3 GB", found[0]["text"])

    def test_a_note_is_not_worth_a_notice(self):
        notes = [checkups.finding(checkups.NOTE, "The disk is filling up")]
        self.assertEqual(notices.look(notices.load(), NOW, results(disk=notes)), [])

    def test_an_update_is_told_only_after_it_has_waited(self):
        state = notices.load()
        self.assertEqual(notices.look(state, NOW, results(waiting="45.1")), [])
        self.assertEqual(state["update_seen"], NOW)
        self.assertEqual(notices.look(state, NOW + notices.DAY, results(waiting="45.1")), [])
        found = notices.look(state, NOW + 4 * notices.DAY, results(waiting="45.1"))
        self.assertEqual([item["subject"] for item in found], ["updates"])
        # Restarted in between: the count starts again.
        notices.look(state, NOW + 5 * notices.DAY, results())
        self.assertEqual(state["update_seen"], 0)

    def test_one_notice_a_day(self):
        found = notices.look(notices.load(), NOW, results(disk=FULL, crashes=CRASHING))
        state = {"last": NOW - 3600, "told": {}, "update_seen": 0}
        self.assertIsNone(notices.choose(found, state, NOW))
        state["last"] = NOW - notices.DAY
        self.assertEqual(notices.choose(found, state, NOW)["subject"], "disk")

    def test_not_the_same_subject_twice_in_a_week(self):
        found = notices.look(notices.load(), NOW, results(disk=FULL, crashes=CRASHING))
        state = {"last": NOW - 2 * notices.DAY, "told": {"disk": NOW - 2 * notices.DAY}, "update_seen": 0}
        self.assertEqual(notices.choose(found, state, NOW)["subject"], "crashes")
        state["told"]["crashes"] = NOW - 2 * notices.DAY
        self.assertIsNone(notices.choose(found, state, NOW))

    def test_the_notice_has_its_three_buttons(self):
        command = notices.command_for(notices.pretended("disk"))
        self.assertEqual(command[0], "notify-send")
        self.assertEqual([part for part in command if part.startswith(("look=", "later=", "stop="))],
                         ["look=Take a look", "later=Not now", "stop=Stop these notices"])
        self.assertIn("The disk is almost full", command)

    def test_a_made_up_notice_can_be_tried_without_showing_it(self):
        line = notices.run(pretend="disk", dry_run=True)
        self.assertIn("The disk is almost full", line)
        self.assertIn("Take a look", line)
        self.assertEqual(notices.load()["last"], 0, "a try leaves no trace")
        self.assertIn("disk", notices.run(pretend="nothing", dry_run=True))

    def test_take_a_look_opens_the_panel_with_the_checkup(self):
        opened = []
        notices.after("look", notices.pretended("crashes"), opened.append)
        self.assertEqual(opened, [{"checkup": "crashes"}])
        notices.after("later", notices.pretended("crashes"), opened.append)
        notices.after("", notices.pretended("crashes"), opened.append)
        self.assertEqual(len(opened), 1)
        self.assertIs(config.load()["notices"], True)

    def test_stop_switches_the_notices_off(self):
        opened = []
        # No real notification while testing.
        with mock.patch.object(notices.shutil, "which", return_value=None):
            notices.after("stop", notices.pretended("disk"), opened.append)
        self.assertEqual(opened, [])
        self.assertIs(config.load()["notices"], False)

    def test_a_damaged_state_file_counts_as_none(self):
        config.data_dir().mkdir(parents=True, exist_ok=True)
        (config.data_dir() / "notices.json").write_text(json.dumps({"last": "soon", "told": ["disk"]}))
        self.assertEqual(notices.load(), {"last": 0, "told": {}, "update_seen": 0})


if __name__ == "__main__":
    unittest.main()
