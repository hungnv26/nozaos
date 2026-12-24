"""Tests for nozaos_ai.history: conversations and the activity log."""

import threading
import time
import unittest

import support
from nozaos_ai import history


class HistoryTestCase(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.history = self.open()

    def open(self, path=None):
        opened = history.History(path)
        self.addCleanup(opened.db.close)
        return opened


class ConversationTest(HistoryTestCase):
    def test_the_file_lives_in_the_users_data_folder(self):
        self.assertTrue((self.data_folder / "history.db").is_file())

    def test_a_path_can_be_given(self):
        elsewhere = self.home / "elsewhere.db"
        self.open(elsewhere).add("c", "user", "hello")
        self.assertTrue(elsewhere.is_file())
        self.assertEqual(self.history.messages("c"), [])

    def test_messages_come_back_in_the_order_they_were_added(self):
        self.history.add("c1", "user", "What time is it?")
        self.history.add("c1", "assistant", "Time to test.")
        self.assertEqual(self.history.messages("c1"), [
            {"role": "user", "content": "What time is it?", "sent": None},
            {"role": "assistant", "content": "Time to test.", "sent": None},
        ])

    def test_conversations_are_kept_apart(self):
        self.history.add("c1", "user", "one")
        self.history.add("c2", "user", "two")
        self.assertEqual([entry["content"] for entry in self.history.messages("c1")], ["one"])
        self.assertEqual([entry["content"] for entry in self.history.messages("c2")], ["two"])
        self.assertEqual(self.history.messages("c3"), [])

    def test_a_limit_keeps_the_newest_messages_in_order(self):
        for number in range(10):
            self.history.add("c", "user", f"message {number}")
        self.assertEqual(
            [entry["content"] for entry in self.history.messages("c", limit=3)],
            ["message 7", "message 8", "message 9"])

    def test_the_model_gets_sent_where_it_differs(self):
        # The person asked for an explanation; the model gets the facts too.
        self.history.add("c", "user", "Explain the Wi-Fi check-up", sent="Explain this: {\"wifi\": \"off\"}")
        self.history.add("c", "assistant", "Wi-Fi is switched off.")
        self.assertEqual(self.history.for_model("c"), [
            {"role": "user", "content": "Explain this: {\"wifi\": \"off\"}"},
            {"role": "assistant", "content": "Wi-Fi is switched off."},
        ])
        # The person still sees their own words.
        self.assertEqual(self.history.messages("c")[0]["content"], "Explain the Wi-Fi check-up")
        self.assertEqual(self.history.messages("c")[0]["sent"], "Explain this: {\"wifi\": \"off\"}")

    def test_the_model_gets_only_the_latest_part_of_a_long_conversation(self):
        for number in range(40):
            self.history.add("c", "user", f"message {number}")
        for_model = self.history.for_model("c")
        self.assertEqual(len(for_model), 24)
        self.assertEqual(for_model[0]["content"], "message 16")
        self.assertEqual(for_model[-1]["content"], "message 39")
        self.assertEqual(len(self.history.for_model("c", limit=2)), 2)

    def test_history_is_still_there_when_opened_again(self):
        self.history.add("c", "user", "remember me")
        self.assertEqual(self.open().messages("c")[0]["content"], "remember me")

    def test_clear_removes_conversations_but_not_the_activity_log(self):
        self.history.add("c", "user", "hello")
        self.history.log("open_app", {"name": "Files"}, "read", "allowed", "Opened Files")
        self.history.clear()
        self.assertEqual(self.history.messages("c"), [])
        self.assertEqual(len(self.history.activity()), 1)

    def test_several_threads_can_write_at_once(self):
        # The service answers D-Bus calls and runs conversations on
        # different threads, all through the one History.
        def write(name):
            for number in range(25):
                self.history.add("shared", "user", f"{name} {number}")

        threads = [threading.Thread(target=write, args=(f"thread {number}",)) for number in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(self.history.messages("shared", limit=1000)), 200)


class ActivityTest(HistoryTestCase):
    def test_an_entry_holds_everything_that_was_logged(self):
        before = time.time()
        entry_id = self.history.log("set_setting", {"value": "dark", "name": "theme"}, "change", "yes", "Switched to the dark theme")
        entries = self.history.activity()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["id"], entry_id)
        self.assertEqual(entry["action"], "set_setting")
        self.assertEqual(entry["arguments"], {"name": "theme", "value": "dark"})
        self.assertEqual(entry["kind"], "change")
        self.assertEqual(entry["decision"], "yes")
        self.assertEqual(entry["result"], "Switched to the dark theme")
        self.assertIs(entry["can_undo"], False)
        self.assertGreaterEqual(entry["time"], before)
        self.assertLessEqual(entry["time"], time.time())
        # Exactly the fields docs/ai-interface.md promises for Activity().
        self.assertEqual(set(entry), {"id", "time", "action", "arguments", "kind", "decision", "result", "can_undo"})

    def test_the_newest_entry_comes_first(self):
        for name in ("first", "second", "third"):
            self.history.log(name, {}, "read", "allowed", "")
        self.assertEqual([entry["action"] for entry in self.history.activity()], ["third", "second", "first"])
        self.assertEqual([entry["action"] for entry in self.history.activity(limit=2)], ["third", "second"])

    def test_refused_actions_are_logged_like_any_other(self):
        self.history.log("delete_everything", {}, "read", "refused", "There is no such action.")
        self.assertEqual(self.history.activity()[0]["decision"], "refused")

    def test_a_very_long_result_is_cut(self):
        # Long enough for the start of what a command printed (level 4).
        self.history.log("find_files", {"query": "a"}, "read", "allowed", "x" * 9000)
        self.assertEqual(len(self.history.activity()[0]["result"]), 2000)

    def test_nothing_to_undo(self):
        self.assertIsNone(self.history.last_undo())
        self.history.log("open_app", {"name": "Files"}, "read", "allowed", "Opened Files")
        self.assertIsNone(self.history.last_undo())

    def test_last_undo_is_the_newest_change_that_can_be_put_back(self):
        first = self.history.log("set_setting", {"name": "theme", "value": "dark"}, "change", "yes", "ok",
                                 undo={"name": "theme", "value": "light"})
        second = self.history.log("set_setting", {"name": "volume", "value": "20"}, "change", "yes", "ok",
                                  undo={"name": "volume", "value": "65"})
        # Something that cannot be undone, done later, does not hide it.
        self.history.log("open_app", {"name": "Files"}, "read", "allowed", "Opened Files")

        self.assertEqual(self.history.last_undo(), {
            "id": second, "action": "set_setting", "undo": {"name": "volume", "value": "65"}})
        flags = {entry["id"]: entry["can_undo"] for entry in self.history.activity()}
        self.assertEqual(flags[first], True)
        self.assertEqual(flags[second], True)

        self.history.clear_undo(second)
        self.assertEqual(self.history.last_undo()["id"], first)
        flags = {entry["id"]: entry["can_undo"] for entry in self.history.activity()}
        self.assertEqual(flags[second], False)
        # The entry itself stays in the log.
        self.assertEqual(len(self.history.activity()), 3)

        self.history.clear_undo(first)
        self.assertIsNone(self.history.last_undo())

    def test_clear_undo_of_an_entry_that_is_not_there_does_nothing(self):
        self.history.log("set_setting", {}, "change", "yes", "ok", undo={"name": "theme", "value": "light"})
        self.history.clear_undo(999)
        self.assertIsNotNone(self.history.last_undo())


if __name__ == "__main__":
    unittest.main()
