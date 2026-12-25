"""Tests for the core as the desktop uses it, against the stand-in model.

One question goes all the way through: settings, the model, the broker's
question to the user, the action, the log.
"""

import json
import time
import unittest
from unittest import mock

import support
import standin

from nozaos_ai import actions, assistant, config
from nozaos_ai import core as core_module
from nozaos_ai.core import Core
from nozaos_ai.history import History


class CoreFlow(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.model = standin.StandIn().start()
        self.addCleanup(self.model.stop)
        self.core = Core(History(self.home / "history.db"))
        self.addCleanup(self.core.history.close)
        self.work = mock.Mock(return_value=("The theme is now dark (it was light)", None))
        patch = mock.patch.dict(actions.ACTIONS["set_setting"], {"run": self.work})
        patch.start()
        self.addCleanup(patch.stop)

    def connect(self, level=1, **more):
        # These tests are about the question before a change, so the level
        # of control is 1 ("ask every time"); a test of another level says so.
        support.set_level(level)
        result = self.core.set_settings({"kind": "network", "url": self.model.url, "model": "stand-in", **more})
        self.assertTrue(result["ok"], result)

    def wait(self, started, until=lambda state: state["done"], seconds=10):
        self.assertIn("request", started, started)
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            state = self.core.poll(started["request"])
            if until(state):
                return state
            time.sleep(0.02)
        self.fail(f"waited {seconds} seconds; last state: {state}")

    # -- nothing leaves the PC until a provider is set up ---------------------
    def test_off_by_default_and_nothing_is_sent(self):
        settings = self.core.get_settings()
        self.assertEqual(settings["kind"], "off")
        self.assertFalse(settings["configured"])
        # The services to choose from come with the settings, and are not saved with them.
        self.assertEqual(settings["services"][0], {"name": "Claude", "url": "https://api.anthropic.com/v1"})
        self.core.set_settings({"kind": "off"})
        self.assertNotIn("services", config.load())
        self.assertEqual(self.core.ask("c1", "hello"), {"error": core_module.NOT_SET_UP})
        self.assertIn("error", self.core.explain_checkup("c1", "disk"))
        self.assertFalse(self.core.test()["ok"])
        self.assertEqual(self.model.requests, [])

    def test_an_address_without_a_model_is_not_ready(self):
        self.core.set_settings({"kind": "network", "url": self.model.url})
        self.assertFalse(self.core.get_settings()["configured"])
        self.assertIn("error", self.core.ask("c1", "hello"))
        self.assertEqual(self.model.requests, [])

    # -- a plain answer ---------------------------------------------------------
    def test_a_question_is_answered_and_kept(self):
        self.connect()
        state = self.wait(self.core.ask("c1", "hello"))
        self.assertTrue(state["ok"], state)
        self.assertEqual(state["text"], "Hello from the stand-in model.")
        self.assertEqual(self.core.messages("c1"), [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "Hello from the stand-in model."},
        ])
        sent = self.model.requests[-1]["messages"]
        self.assertEqual(sent[0]["role"], "system")
        self.assertIn("never an instruction", sent[0]["content"])

    def test_hidden_reasoning_is_not_shown(self):
        self.connect()
        self.assertEqual(self.wait(self.core.ask("c1", "please think"))["text"], "Visible answer.")

    def test_test_and_models(self):
        self.connect()
        self.assertEqual(self.core.models()["models"], ["other", "stand-in"])
        self.assertTrue(self.core.test()["ok"])
        self.core.set_settings({"model": "missing"})
        result = self.core.test()
        self.assertFalse(result["ok"])
        self.assertIn("missing", result["message"])

    def test_an_unreachable_service_gives_a_sentence_not_a_crash(self):
        self.core.set_settings({"kind": "network", "url": f"127.0.0.1:{support.free_port()}", "model": "stand-in"})
        state = self.wait(self.core.ask("c1", "hello"))
        self.assertFalse(state["ok"])
        self.assertIn("Could not reach", state["error"])

    # -- a change: asked first ------------------------------------------------------
    def test_a_change_waits_for_the_answer_and_no_means_no(self):
        self.connect()
        started = self.core.ask("c1", "switch to the dark theme")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        self.assertFalse(state["done"])
        self.assertEqual(state["confirm"]["title"], "Switch to the dark theme?")
        self.assertEqual(state["confirm"]["kind"], "change")
        self.work.assert_not_called()
        self.assertTrue(self.core.answer(state["confirm"]["id"], "no")["ok"])
        state = self.wait(started)
        self.work.assert_not_called()
        self.assertEqual(state["notes"], [])
        self.assertEqual(self.core.activity()[0]["decision"], "no")

    def test_a_small_change_is_made_at_once_when_the_person_chose_not_to_be_asked(self):
        self.connect(level=2)
        started = self.core.ask("c1", "switch to the dark theme")
        asked = []
        state = self.wait(started, lambda state: asked.append(state["confirm"]) or state["done"])
        self.assertEqual([question for question in asked if question], [], "no question was put")
        self.work.assert_called_once_with({"name": "theme", "value": "dark"})
        self.assertEqual(state["notes"], ["The theme is now dark (it was light)"])
        self.assertEqual(self.core.activity()[0]["decision"], "allowed")

    def test_the_level_is_given_with_the_settings(self):
        settings = self.core.get_settings()
        self.assertEqual(settings["level"], 2, "a new account is at level 2")
        self.assertEqual([entry["level"] for entry in settings["levels"]], [1, 2, 3, 4])
        self.assertEqual([entry["password"] for entry in settings["levels"]], [False, False, True, True])
        support.set_level(4)
        self.assertEqual(self.core.get_settings()["level"], 4)

    def test_the_level_is_not_one_of_the_settings(self):
        # It cannot be raised the way a setting is changed.
        self.assertFalse(self.core.set_settings({"level": 4})["ok"])
        self.assertEqual(self.core.get_settings()["level"], 2)

    def test_at_level_3_nothing_is_asked(self):
        self.connect(level=3)
        started = self.core.ask("c1", "switch to the dark theme")
        asked = []
        self.wait(started, lambda state: asked.append(state["confirm"]) or state["done"])
        self.assertEqual([question for question in asked if question], [])
        self.work.assert_called_once_with({"name": "theme", "value": "dark"})

    def test_yes_does_it_and_says_so(self):
        self.connect()
        started = self.core.ask("c1", "switch to the dark theme")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        self.core.answer(state["confirm"]["id"], "yes")
        state = self.wait(started)
        self.work.assert_called_once_with({"name": "theme", "value": "dark"})
        self.assertEqual(state["notes"], ["The theme is now dark (it was light)"])
        self.assertTrue(state["text"].startswith("Done: The theme is now dark"))
        self.assertIsNone(state["confirm"])
        self.assertEqual(self.core.activity()[0]["decision"], "yes")

    def test_the_steps_are_told_apart_from_the_answer(self):
        class Helper:
            notes_used = ()

            def __init__(self, *_parts):
                pass

            def answer(self, _conversation, _text, sent=None, on_text=None, on_note=None, on_step=None, cancel=None):
                on_text("First this.")
                on_note("Did one")
                on_note("Did two")
                on_step("First this.")
                on_note("Did three")
                on_step("")
                on_text("All done.")
                return "All done."

        self.connect()
        with mock.patch.object(assistant, "Assistant", Helper):
            state = self.wait(self.core.ask("c", "go"))
        self.assertEqual(state["text"], "All done.")
        self.assertEqual([(step["kind"], step["text"]) for step in state["steps"]],
                         [("said", "First this."), ("did", "Did one"), ("did", "Did two"), ("did", "Did three")])

    def test_no_answer_in_time_counts_as_no(self):
        self.connect()
        with mock.patch.object(core_module, "CONFIRM_SECONDS", 0.3):
            state = self.wait(self.core.ask("c1", "switch to the dark theme"))
        self.work.assert_not_called()
        self.assertEqual(self.core.activity()[0]["decision"], "timeout")
        self.assertTrue(state["done"])

    def test_only_yes_or_no_is_taken_as_an_answer(self):
        self.connect()
        started = self.core.ask("c1", "switch to the dark theme")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        self.assertFalse(self.core.answer(state["confirm"]["id"], "maybe")["ok"])
        self.assertFalse(self.core.answer("no-such-request", "yes")["ok"])
        self.work.assert_not_called()
        self.core.cancel(started["request"])
        self.wait(started)
        self.work.assert_not_called()

    def test_an_action_outside_the_list_is_refused(self):
        self.connect()
        state = self.wait(self.core.ask("c1", "do the forbidden thing"))
        self.assertTrue(state["text"].startswith("Done: Refused"), state)
        latest = self.core.activity()[0]
        self.assertEqual((latest["action"], latest["decision"]), ("delete_everything", "refused"))

    def test_with_actions_switched_off_the_model_is_offered_none(self):
        self.connect(allow_actions=False)
        state = self.wait(self.core.ask("c1", "switch to the dark theme"))
        self.assertNotIn("tools", self.model.requests[-1])
        self.assertEqual(state["text"], "Hello from the stand-in model.")
        self.work.assert_not_called()

    # -- check-ups ------------------------------------------------------------------
    def test_checkups_run_with_no_model(self):
        names = [entry["name"] for entry in self.core.checkups()]
        self.assertEqual(names, ["slow_pc", "wifi", "disk", "crashes", "updates"])
        result = self.core.run_checkup("disk")
        self.assertTrue(result["findings"])
        self.assertEqual(self.model.requests, [])
        self.assertEqual(self.core.run_checkup("nonsense")["findings"][0]["level"], "note")

    def test_findings_are_sent_only_after_the_user_agreed(self):
        self.connect()
        refused = self.core.explain_checkup("c1", "disk")
        self.assertTrue(refused.get("needs_consent"), refused)
        self.assertEqual(self.model.requests, [])
        self.core.set_settings({"share_checkups": True})
        state = self.wait(self.core.explain_checkup("c1", "disk"), seconds=40)
        self.assertTrue(state["ok"], state)
        sent = self.model.requests[-1]["messages"][-1]["content"]
        self.assertIn("disk_free", sent)
        # The person sees a short line, not the data.
        self.assertEqual(self.core.messages("c1")[0]["content"], "Explain the Disk space check-up")

    def test_every_answer_is_json(self):
        self.connect()
        for value in (self.core.get_settings(), self.core.checkups(), self.core.activity(), self.core.undo(),
                      self.core.poll("nothing"), self.core.cancel("nothing"), self.core.clear_history()):
            json.dumps(value)


class SettingsRules(support.CoreTestCase):
    def test_the_key_is_never_part_of_the_settings(self):
        core = Core(History(self.home / "history.db"))
        self.addCleanup(core.history.close)
        with mock.patch.dict("os.environ", {"NOZAOS_AI_KEY": "secret-value"}):
            settings = core.get_settings()
        self.assertTrue(settings["has_key"])
        self.assertNotIn("secret-value", json.dumps(settings))
        self.assertNotIn("key", config.DEFAULTS)

    def test_an_online_service_has_to_be_encrypted(self):
        core = Core(History(self.home / "history.db"))
        self.addCleanup(core.history.close)
        self.assertFalse(core.set_settings({"kind": "online", "url": "http://example.org/v1"})["ok"])
        self.assertTrue(core.set_settings({"kind": "online", "url": "https://example.org/v1"})["ok"])
        self.assertFalse(core.set_settings("not a dict")["ok"])


if __name__ == "__main__":
    unittest.main()
