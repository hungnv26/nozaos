"""Correcting a spoken question that was heard wrong (Core.correct): what it
changed is put back, and it leaves the conversation."""

import json
import time
import unittest
from unittest import mock

import support

from nozaos_ai import actions, assistant
from nozaos_ai.core import Core
from nozaos_ai.history import History


class Correct(support.CoreTestCase):
    """The model is a list of what it does for each question."""

    def setUp(self):
        super().setUp()
        self.core = Core(History(self.home / "history.db"))
        self.addCleanup(self.core.history.close)
        support.set_level(4)
        self.core.set_settings({"kind": "network", "url": "http://127.0.0.1:9/v1", "model": "none"})
        self.theme = "light"

        def set_setting(arguments):
            before, self.theme = self.theme, arguments["value"]
            return f"The theme is now {self.theme} (it was {before})", {"action": "set_setting", "arguments": {"name": "theme", "value": before}}

        for name, work in (("set_setting", set_setting), ("run_command", lambda arguments: (f"Ran: {arguments['command']}", None))):
            patch = mock.patch.dict(actions.ACTIONS[name], {"run": work})
            patch.start()
            self.addCleanup(patch.stop)
        self.asked, self.plan = [], {}
        test = self

        class Provider:
            def chat(self, messages, tools=None, on_text=None, cancel=None):
                question = messages[-1]
                if question["role"] == "user":
                    test.asked.append([dict(message) for message in messages])
                    calls = test.plan.get(question["content"].partition("\n")[0], [])
                    if calls == "wait":
                        cancel.wait(5)
                    elif calls:
                        return {"content": "", "tool_calls": [{"id": str(n), "name": name, "arguments": arguments}
                                                              for n, (name, arguments) in enumerate(calls)]}
                on_text("Here you are.")
                return {"content": "Here you are.", "tool_calls": []}

        patch = mock.patch.object(self.core, "_provider", lambda **_named: Provider())
        patch.start()
        self.addCleanup(patch.stop)

    def finish(self, started):
        deadline = time.monotonic() + 10
        while not (state := self.core.poll(started["request"]))["done"]:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.01)
        self.assertTrue(state["ok"], state)
        self.core.requests[started["request"]].settled.wait(5)
        return state

    def test_what_it_changed_is_put_back_and_the_model_never_hears_of_it(self):
        self.finish(self.core.ask("c", "hello"))
        self.plan["Turn on park mode"] = [("set_setting", {"name": "theme", "value": "dark"})]
        first = self.core.ask("c", "Turn on park mode")
        self.finish(first)
        self.assertEqual(self.theme, "dark")
        state = self.finish(self.core.correct(first["request"], "c", "Is there a park nearby?"))
        self.assertEqual(self.theme, "light")
        self.assertIn("The theme is now light", state["steps"][0]["text"])
        self.assertNotIn("park mode", json.dumps(self.asked[-1]))
        self.assertEqual(self.asked[-1][-1]["content"], "Is there a park nearby?")
        self.assertEqual([entry["content"] for entry in self.core.messages("c")],
                         ["hello", "Here you are.", "Is there a park nearby?", "Here you are."])
        # The log still has all of it, and it is not undone a second time.
        self.assertEqual([entry["decision"] for entry in self.core.activity()], ["undo", "allowed"])
        self.assertIsNone(self.core.history.last_undo())

    def test_what_cannot_be_put_back_is_said(self):
        self.plan["Clean the desk"] = [("run_command", {"command": "touch ~/x"}), ("set_setting", {"name": "theme", "value": "dark"})]
        first = self.core.ask("c", "Clean the desk")
        self.finish(first)
        state = self.finish(self.core.correct(first["request"], "c", "Clean the disk"))
        self.assertEqual(self.theme, "light")
        self.assertIn("could not be put back: Ran: touch ~/x", state["steps"][1]["text"])
        self.assertTrue(self.asked[-1][-1]["content"].startswith("Clean the disk\n\n[From NozaOS"))
        # The person sees only their own words.
        self.assertEqual(self.core.messages("c")[0]["content"], "Clean the disk")

    def test_older_changes_stay(self):
        self.plan["dark please"] = [("set_setting", {"name": "theme", "value": "dark"})]
        self.finish(self.core.ask("c", "dark please"))
        first = self.core.ask("c", "what is thyme")
        self.finish(first)
        state = self.finish(self.core.correct(first["request"], "c", "what is the time"))
        self.assertEqual((self.theme, state["steps"]), ("dark", []))

    def test_an_answer_on_its_way_is_ended_first(self):
        self.plan["Tell me a very long story"] = "wait"
        first = self.core.ask("c", "Tell me a very long story")
        while not self.asked:
            time.sleep(0.01)
        self.finish(self.core.correct(first["request"], "c", "Tell me the time"))
        self.assertEqual([entry["content"] for entry in self.core.messages("c")], ["Tell me the time", "Here you are."])

    def test_after_the_service_started_anew_it_still_works(self):
        self.finish(self.core.ask("c", "Turn on park mode"))
        self.core.requests.clear()
        self.finish(self.core.correct("gone", "c", "Turn on dark mode"))
        self.assertEqual(self.core.messages("c")[0]["content"], "Turn on dark mode")

    def test_nothing_before_and_nothing_said(self):
        self.finish(self.core.correct("", "new", "hello"))
        self.assertIn("error", self.core.correct("", "new", "  "))
        self.assertEqual(self.core.messages("new")[0]["content"], "hello")
        self.assertTrue(assistant.RULES_FULL)


if __name__ == "__main__":
    unittest.main()
