"""Tests for "Helped" and "Did not help", and for the notes that come of
them (change plan 12b), through the core as the desktop and the command
line use it, against the stand-in model.

The stand-in never answers with the two lines of a note, so the notes
written here are the ones made without a model. test_notes.py tries a
model that does answer.
"""

import contextlib
import io
import json
import time
import unittest
from unittest import mock

import support
import standin

from nozaos_ai import actions, cli, config, notes
from nozaos_ai.core import Core
from nozaos_ai.history import History


class Stored(support.CoreTestCase):
    """What history.py keeps."""

    def setUp(self):
        super().setUp()
        self.history = History()
        self.addCleanup(self.history.close)

    def test_it_is_kept_on_the_pc_next_to_the_conversations(self):
        self.history.add_feedback("c1", "r1", "", True)
        self.assertTrue((self.data_folder / "history.db").is_file())
        again = History()
        self.addCleanup(again.close)
        self.assertEqual(len(again.feedback()), 1)

    def test_an_entry_holds_what_was_said_and_no_text_of_the_conversation(self):
        before = time.time()
        self.history.add("c1", "user", "a private question")
        entry_id = self.history.add_feedback("c1", "r1", "", True, used=["2026-12-23-abc"])
        entry = self.history.feedback()[0]
        self.assertEqual(entry, {
            "id": entry_id, "time": entry["time"], "conversation": "c1", "answer": "r1", "checkup": "",
            "helped": True, "note": "", "used": ["2026-12-23-abc"],
        })
        self.assertGreaterEqual(entry["time"], before)
        self.assertNotIn("private question", json.dumps(self.history.feedback()))

    def test_the_newest_entry_comes_first(self):
        self.history.add_feedback("c1", "r1", "", True)
        self.history.add_feedback("", "", "disk", False)
        self.history.add_feedback("c2", "r2", "", False)
        self.assertEqual([entry["conversation"] or entry["checkup"] for entry in self.history.feedback()], ["c2", "disk", "c1"])
        self.assertEqual(len(self.history.feedback(limit=2)), 2)

    def test_a_second_verdict_about_the_same_answer_takes_the_place_of_the_first(self):
        self.history.add_feedback("c1", "r1", "", True)
        self.history.add_feedback("c1", "r2", "", True)
        self.history.add_feedback("c1", "r1", "", False)
        self.assertEqual([(entry["answer"], entry["helped"]) for entry in self.history.feedback()], [("r1", False), ("r2", True)])

    def test_every_verdict_about_a_checkup_is_kept(self):
        self.history.add_feedback("", "", "disk", True)
        self.history.add_feedback("", "", "disk", False)
        self.assertEqual(len(self.history.feedback()), 2)

    def test_the_note_that_came_of_it_is_remembered(self):
        entry_id = self.history.add_feedback("c1", "r1", "", True)
        self.history.set_feedback_note(entry_id, "2026-12-23-c1")
        self.assertEqual(self.history.feedback()[0]["note"], "2026-12-23-c1")

    def test_steps_are_kept_per_conversation_in_order(self):
        self.history.add_step("c1", "run_checkup", {"name": "wifi"}, "read", "Wi-Fi and network")
        self.history.add_step("c2", "open_app", {"name": "Files"}, "read", "Opened Files")
        self.history.add_step("c1", "restart_service", {"name": "cups"}, "admin", "x" * 2000)
        steps = self.history.steps("c1")
        self.assertEqual([step["action"] for step in steps], ["run_checkup", "restart_service"])
        self.assertLessEqual(steps[0].pop("time"), time.time())
        self.assertEqual(steps[0], {"action": "run_checkup", "arguments": {"name": "wifi"}, "kind": "read", "result": "Wi-Fi and network"})
        self.assertEqual(len(steps[1]["result"]), 500)
        self.assertEqual(self.history.steps("c3"), [])

    def test_what_the_person_wrote_last_before_a_moment(self):
        self.assertEqual(self.history.asked_before("c1", time.time()), "")
        self.history.add("c1", "user", "hello")
        self.history.add("c1", "assistant", "Hello.")
        self.history.add("c1", "user", "my wifi drops")
        self.history.add("c2", "user", "something else")
        moment = time.time()
        self.history.add("c1", "user", "thanks")
        self.assertEqual(self.history.asked_before("c1", moment), "my wifi drops")
        self.assertEqual(self.history.asked_before("c1", 0), "")

    def test_what_was_said_about_an_answer(self):
        self.assertIsNone(self.history.verdict("c1", "r1"))
        self.history.add_feedback("c1", "r1", "", True)
        self.assertIs(self.history.verdict("c1", "r1"), True)
        self.history.add_feedback("c1", "r1", "", False)
        self.assertIs(self.history.verdict("c1", "r1"), False)
        self.assertIsNone(self.history.verdict("c1", "r2"))

    def test_the_latest_conversation(self):
        self.assertEqual(self.history.latest_conversation(), "")
        self.history.add("c1", "user", "one")
        self.history.add("c2", "user", "two")
        self.history.add("c1", "assistant", "three")
        self.assertEqual(self.history.latest_conversation(), "c1")

    def test_clearing_the_conversations_clears_their_steps_but_not_what_was_said_about_them(self):
        self.history.add("c1", "user", "hello")
        self.history.add_step("c1", "run_checkup", {"name": "wifi"}, "read", "Wi-Fi and network")
        self.history.add_feedback("c1", "r1", "", True)
        self.history.clear()
        self.assertEqual(self.history.steps("c1"), [])
        self.assertEqual(len(self.history.feedback()), 1)

    def test_a_history_file_from_before_gets_the_new_tables(self):
        import sqlite3
        path = self.home / "old.db"
        old = sqlite3.connect(str(path))
        old.executescript(
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, conversation TEXT NOT NULL, role TEXT NOT NULL,"
            " content TEXT NOT NULL, sent TEXT, created REAL NOT NULL);"
            "INSERT INTO messages (conversation, role, content, created) VALUES ('c1', 'user', 'from before', 1.0);")
        old.commit()
        old.close()
        opened = History(path)
        self.addCleanup(opened.close)
        self.assertEqual(opened.messages("c1")[0]["content"], "from before")
        opened.add_feedback("c1", "", "", True)
        opened.add_step("c1", "run_checkup", {"name": "disk"}, "read", "Disk space")
        self.assertEqual(len(opened.feedback()), 1)


class FlowTestCase(support.CoreTestCase):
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

    def connect(self, **more):
        # These tests are about the question before a change, so it is
        # switched on; a test of the other way says ask_before_changes=False.
        result = self.core.set_settings({"kind": "network", "url": self.model.url, "model": "stand-in",
                                         "ask_before_changes": True, **more})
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

    def change_theme(self, conversation="c1", choice="yes"):
        """Asks for the dark theme and answers the question. Returns the request's id."""
        started = self.core.ask(conversation, "switch to the dark theme")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        self.core.answer(state["confirm"]["id"], choice)
        self.wait(started)
        return started["request"]

    def note(self, note_id, seconds=10):
        """The note once it has been written."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            for entry in self.core.notes():
                if entry["id"] == note_id:
                    return entry
            time.sleep(0.02)
        self.fail(f"the note {note_id} was not written in {seconds} seconds")

    def settle(self):
        """Gives a note that should not be written the time to be written."""
        time.sleep(0.4)


class Feedback(FlowTestCase):
    def test_what_is_not_helped_or_not_is_refused(self):
        for entry in (None, "helped", [], {}, {"helped": "yes"}, {"helped": 1}, {"conversation": "c1"}):
            with self.subTest(entry=entry):
                result = self.core.feedback(entry)
                self.assertFalse(result["ok"])
                self.assertTrue(result["message"])
        self.assertEqual(self.core.feedback_log(), [])

    def test_there_has_to_be_an_answer_to_say_it_about(self):
        self.assertFalse(self.core.feedback({"helped": True})["ok"])
        self.assertFalse(self.core.feedback({"helped": True, "conversation": "never-was"})["ok"])
        self.assertEqual(self.core.feedback_log(), [])

    def test_helped_about_a_plain_answer_is_kept_and_leaves_no_note(self):
        self.connect()
        started = self.core.ask("c1", "hello")
        self.wait(started)
        requests = len(self.model.requests)
        result = self.core.feedback({"helped": True, "conversation": "c1", "answer": started["request"]})
        self.assertEqual(result, {"ok": True, "message": "Thanks.", "note": ""})
        self.settle()
        self.assertEqual(self.core.notes(), [])
        self.assertEqual(len(self.model.requests), requests, "no model is asked for a note either")
        entry = self.core.feedback_log()[0]
        self.assertEqual((entry["conversation"], entry["answer"], entry["helped"], entry["note"]),
                         ("c1", started["request"], True, ""))

    def test_did_not_help_is_kept_too(self):
        self.connect()
        self.wait(self.core.ask("c1", "hello"))
        result = self.core.feedback({"helped": False, "conversation": "c1"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["note"], "")
        self.assertIs(self.core.feedback_log()[0]["helped"], False)

    def test_feedback_about_a_checkup(self):
        result = self.core.feedback({"helped": False, "checkup": "disk"})
        self.assertTrue(result["ok"], result)
        entry = self.core.feedback_log()[0]
        self.assertEqual((entry["checkup"], entry["conversation"], entry["helped"]), ("disk", "", False))
        self.assertFalse(self.core.feedback({"helped": True, "checkup": "nonsense"})["ok"])
        self.assertEqual(len(self.core.feedback_log()), 1)
        self.assertEqual(self.model.requests, [], "nothing about it goes to a model")

    def test_without_a_conversation_it_is_about_the_newest_one(self):
        self.connect()
        self.wait(self.core.ask("c1", "hello"))
        self.wait(self.core.ask("c2", "hello again"))
        self.core.feedback({"helped": True})
        self.assertEqual(self.core.feedback_log()[0]["conversation"], "c2")

    def test_everything_answers_in_json(self):
        self.connect()
        self.wait(self.core.ask("c1", "hello"))
        for value in (self.core.feedback({"helped": True}), self.core.feedback("nonsense"), self.core.feedback_log(),
                      self.core.notes(), self.core.remove_note("none"), self.core.remove_notes()):
            json.dumps(value)


class NotesFromFeedback(FlowTestCase):
    def test_a_change_that_helped_leaves_a_note(self):
        self.connect()
        request = self.change_theme()
        result = self.core.feedback({"helped": True, "conversation": "c1", "answer": request})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["note"], time.strftime("%Y-%m-%d") + "-c1")
        self.assertIn("note", result["message"])
        note = self.note(result["note"])
        self.assertEqual(note["problem"], "switch to the dark theme")
        self.assertIn("The theme is now dark (it was light).", note["text"])
        self.assertIn("Date: " + time.strftime("%Y-%m-%d"), note["text"])
        self.assertEqual(note["path"], str(self.data_folder / "notes" / (result["note"] + ".md")))
        # Exactly what docs/ai-interface.md promises for Notes().
        self.assertEqual(set(note), {"id", "time", "problem", "text", "path"})

    def test_the_feedback_remembers_its_note(self):
        self.connect()
        self.change_theme()
        result = self.core.feedback({"helped": True, "conversation": "c1"})
        self.note(result["note"])
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not self.core.feedback_log()[0]["note"]:
            time.sleep(0.02)
        self.assertEqual(self.core.feedback_log()[0]["note"], result["note"])

    def test_the_model_is_asked_for_the_note_and_the_note_is_made_without_it_when_it_answers_something_else(self):
        self.connect()
        self.change_theme()
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        asked = self.model.requests[-1]
        self.assertEqual(asked["messages"][0]["content"], notes.WRITING_RULES)
        self.assertNotIn("tools", asked)
        self.assertIn("Person: switch to the dark theme", asked["messages"][1]["content"])
        # The stand-in said hello instead; the note is the one made from what was carried out.
        self.assertNotIn("Hello from the stand-in", note["problem"])
        self.assertIn("What worked on this PC: The theme is now dark (it was light).", note["text"])

    def test_a_model_that_cannot_be_reached_still_leaves_a_note(self):
        self.connect()
        self.change_theme()
        self.core.set_settings({"url": f"127.0.0.1:{support.free_port()}"})
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        self.assertIn("The theme is now dark (it was light).", note["text"])

    def test_with_the_assistant_switched_off_the_note_is_written_and_nothing_is_sent(self):
        self.connect()
        self.change_theme()
        self.core.set_settings({"kind": "off"})
        requests = len(self.model.requests)
        self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        self.assertEqual(len(self.model.requests), requests)

    def test_a_change_the_person_refused_is_not_something_that_worked(self):
        self.connect()
        request = self.change_theme(choice="no")
        result = self.core.feedback({"helped": True, "conversation": "c1", "answer": request})
        self.assertEqual(result["note"], "")
        self.settle()
        self.assertEqual(self.core.notes(), [])
        self.assertEqual(self.core.history.steps("c1"), [])

    def test_an_explained_checkup_that_helped_leaves_a_note(self):
        self.connect(share_checkups=True)
        started = self.core.explain_checkup("c1", "disk")
        self.wait(started, seconds=40)
        steps = self.core.history.steps("c1")
        self.assertEqual([(step["action"], step["arguments"]) for step in steps], [("run_checkup", {"name": "disk"})])
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1", "answer": started["request"]})["note"])
        self.assertEqual(note["problem"], "Explain the Disk space check-up")
        self.assertIn("Ran the Disk space check-up.", note["text"])

    def test_did_not_help_takes_the_note_back(self):
        self.connect()
        self.change_theme()
        self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        self.change_theme("c2")
        other = self.note(self.core.feedback({"helped": True, "conversation": "c2"})["note"])
        self.assertTrue(self.core.feedback({"helped": False, "conversation": "c1"})["ok"])
        self.assertEqual([entry["id"] for entry in self.core.notes()], [other["id"]])

    def test_did_not_help_about_another_answer_leaves_the_note(self):
        self.connect()
        started = self.core.ask("c1", "hello")
        self.wait(started)
        request = self.change_theme()
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1", "answer": request})["note"])
        self.core.feedback({"helped": False, "conversation": "c1", "answer": started["request"]})
        self.assertEqual([entry["id"] for entry in self.core.notes()], [note["id"]])
        # A change of mind about the answer the note came from takes it back.
        self.core.feedback({"helped": False, "conversation": "c1", "answer": request})
        self.assertEqual(self.core.notes(), [])

    def test_the_note_names_the_question_that_led_to_the_change(self):
        self.connect()
        self.wait(self.core.ask("c1", "hello"))
        request = self.change_theme()
        self.wait(self.core.ask("c1", "thank you"))
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1", "answer": request})["note"])
        self.assertEqual(note["problem"], "switch to the dark theme")

    def test_helped_twice_in_one_conversation_is_one_note(self):
        self.connect()
        first = self.change_theme()
        self.note(self.core.feedback({"helped": True, "conversation": "c1", "answer": first})["note"])
        second = self.change_theme()
        self.note(self.core.feedback({"helped": True, "conversation": "c1", "answer": second})["note"])
        self.settle()
        self.assertEqual(len(self.core.notes()), 1)
        self.assertEqual(len(self.core.feedback_log()), 2)


class TheSwitch(FlowTestCase):
    def test_notes_are_kept_unless_switched_off(self):
        self.assertIs(config.DEFAULTS["keep_notes"], True)
        self.assertIs(self.core.get_settings()["keep_notes"], True)
        self.assertTrue(self.core.set_settings({"keep_notes": False})["ok"])
        self.assertIs(self.core.get_settings()["keep_notes"], False)
        self.assertFalse(self.core.set_settings({"keep_notes": "no"})["ok"])

    def test_switched_off_no_note_is_written(self):
        self.connect(keep_notes=False)
        request = self.change_theme()
        requests = len(self.model.requests)
        result = self.core.feedback({"helped": True, "conversation": "c1", "answer": request})
        self.assertEqual(result, {"ok": True, "message": "Thanks.", "note": ""})
        self.settle()
        self.assertEqual(self.core.notes(), [])
        self.assertFalse((self.data_folder / "notes").exists())
        self.assertEqual(len(self.model.requests), requests, "and no model is asked to write one")
        # What the person said is still kept.
        self.assertIs(self.core.feedback_log()[0]["helped"], True)

    def test_switched_off_no_note_is_read(self):
        self.connect()
        self.change_theme()
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        self.core.set_settings({"keep_notes": False})
        started = self.core.ask("c2", "switch to the dark theme")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        self.core.cancel(started["request"])
        self.assertNotIn("Notes from earlier", self.model.requests[-1]["messages"][0]["content"])
        self.assertEqual(state["notes"], [])
        # Switching off removes nothing: that is for the person to do.
        self.assertEqual([entry["id"] for entry in self.core.notes()], [note["id"]])

    def test_switched_on_again_the_notes_are_read_again(self):
        self.connect()
        self.change_theme()
        self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        self.core.set_settings({"keep_notes": False})
        self.core.set_settings({"keep_notes": True, "allow_actions": False})
        self.wait(self.core.ask("c2", "switch to the dark theme"))
        self.assertIn("Notes from earlier", self.model.requests[-1]["messages"][0]["content"])


class TheSecondTime(FlowTestCase):
    def test_the_note_is_given_to_the_model_when_the_problem_comes_back(self):
        self.connect()
        self.change_theme()
        note = self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        # A new conversation, another day.
        started = self.core.ask("c2", "please switch to the dark theme again")
        state = self.wait(started, lambda state: state["confirm"] or state["done"])
        system = self.model.requests[-1]["messages"][0]["content"]
        self.assertIn("Notes from earlier on this PC: reference only.", system)
        self.assertIn("The theme is now dark (it was light).", system)
        self.assertEqual(state["notes"], ["Looked at a note from earlier on this PC: switch to the dark theme"])
        # The change is asked for as it was the first time.
        self.assertEqual(state["confirm"]["title"], "Switch to the dark theme?")
        self.core.answer(state["confirm"]["id"], "yes")
        self.wait(started)
        # Saying that this helped records which note the answer had.
        self.core.feedback({"helped": True, "conversation": "c2", "answer": started["request"]})
        self.assertEqual(self.core.feedback_log()[0]["used"], [note["id"]])

    def test_a_question_about_something_else_gets_no_note(self):
        self.connect()
        self.change_theme()
        self.note(self.core.feedback({"helped": True, "conversation": "c1"})["note"])
        state = self.wait(self.core.ask("c2", "how do I take a screenshot"))
        self.assertNotIn("Notes from earlier", self.model.requests[-1]["messages"][0]["content"])
        self.assertEqual(state["notes"], [])

    def test_the_note_is_not_stored_with_the_conversation(self):
        self.connect(allow_actions=False)
        (self.data_folder / "notes").mkdir(parents=True)
        (self.data_folder / "notes" / "theme.md").write_text("# Dark theme switch\n\nIt is in Settings.\n")
        self.wait(self.core.ask("c1", "where is the dark theme switch"))
        self.assertEqual(self.core.messages("c1")[0], {"role": "user", "content": "where is the dark theme switch"})
        self.assertNotIn("It is in Settings", json.dumps(self.core.history.messages("c1")))


class Removing(FlowTestCase):
    def setUp(self):
        super().setUp()
        folder = self.data_folder / "notes"
        folder.mkdir(parents=True)
        for name in ("one", "two", "three"):
            (folder / f"{name}.md").write_text(f"# Note {name}\n\ntext\n")

    def test_one_note(self):
        self.assertEqual(self.core.remove_note("two"), {"ok": True, "message": "The note was removed."})
        self.assertEqual(sorted(entry["id"] for entry in self.core.notes()), ["one", "three"])
        self.assertFalse(self.core.remove_note("two")["ok"])
        self.assertFalse(self.core.remove_note("../history")["ok"])
        self.assertTrue((self.home / "history.db").is_file())

    def test_all_notes(self):
        self.assertEqual(self.core.remove_notes(), {"ok": True, "message": "Removed 3 notes."})
        self.assertEqual(self.core.notes(), [])
        self.assertEqual(self.core.remove_notes(), {"ok": True, "message": "There were no notes to remove."})

    def test_one_note_is_counted_as_one(self):
        self.core.remove_note("one")
        self.core.remove_note("two")
        self.assertEqual(self.core.remove_notes()["message"], "Removed one note.")


class CommandLine(FlowTestCase):
    """`nozaos-ai --direct ...`, which runs a core of its own in the same
    folders, the way it is used to try things on a test PC."""

    def run_command(self, *arguments):
        made = []

        def make():
            # The command leaves its history to the end of the program;
            # here the program goes on, so it is closed by hand.
            made.append(Core())
            return made[-1]

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch("nozaos_ai.core.Core", make):
            status = cli.main(["--direct", *arguments])
        for core in made:
            core.history.close()
        return status, out.getvalue(), err.getvalue()

    def setUp(self):
        super().setUp()
        # The command opens the history where the service keeps it.
        self.core.history.close()
        self.core = Core()
        self.addCleanup(self.core.history.close)

    def test_helped_writes_a_note_and_says_where(self):
        self.connect()
        self.change_theme()
        status, out, err = self.run_command("helped")
        self.assertEqual((status, err), (0, ""))
        path = self.data_folder / "notes" / (time.strftime("%Y-%m-%d") + "-c1.md")
        self.assertEqual(out.splitlines(), ["Thanks. A short note about what worked is kept on this PC for next time.", str(path)])
        self.assertIn("The theme is now dark", path.read_text())

    def test_notes_note_and_forget(self):
        self.connect()
        self.change_theme()
        self.run_command("helped")
        name = time.strftime("%Y-%m-%d") + "-c1"
        status, out, _err = self.run_command("notes")
        self.assertEqual(status, 0)
        self.assertEqual(out.strip(), f"{name}  {time.strftime('%Y-%m-%d')}  switch to the dark theme")
        status, out, _err = self.run_command("note", name)
        self.assertEqual(status, 0)
        self.assertTrue(out.startswith("switch to the dark theme\n\nWhat worked on this PC:"), out)
        self.assertEqual(self.run_command("note", "nothing")[0], 1)
        self.assertEqual(self.run_command("forget")[0], 2)
        self.assertEqual(self.run_command("forget", "nothing")[0], 1)
        status, out, _err = self.run_command("forget", name)
        self.assertEqual((status, out.strip()), (0, "The note was removed."))
        self.assertEqual(self.run_command("notes")[1], "")

    def test_forget_all(self):
        folder = self.data_folder / "notes"
        folder.mkdir(parents=True)
        (folder / "one.md").write_text("# One\n\ntext\n")
        (folder / "two.md").write_text("# Two\n\ntext\n")
        status, out, _err = self.run_command("forget", "all")
        self.assertEqual((status, out.strip()), (0, "Removed 2 notes."))

    def test_not_helped_and_the_list_of_what_was_said(self):
        self.connect()
        self.wait(self.core.ask("c1", "hello"))
        status, out, _err = self.run_command("not-helped")
        self.assertEqual((status, out.strip()), (0, "Thanks. Sorry that did not help."))
        status, out, _err = self.run_command("helped", "disk")
        self.assertEqual((status, out.strip()), (0, "Thanks."))
        self.assertEqual(self.run_command("helped", "nonsense")[0], 1)
        status, out, _err = self.run_command("feedback")
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("helped  disk", lines[0])
        self.assertIn("did not help  c1", lines[1])

    def test_nothing_to_say_it_about(self):
        status, out, _err = self.run_command("helped")
        self.assertEqual((status, out.strip()), (1, "There is no answer to say that about."))

    def test_the_switch_from_the_command_line(self):
        status, out, _err = self.run_command("set", "keep_notes=no")
        self.assertEqual(status, 0, out)
        self.assertIs(config.load()["keep_notes"], False)
        self.assertIn("Notes about what worked are kept: no", self.run_command("status")[1])
        self.run_command("set", "keep_notes=yes")
        self.assertIn("Notes about what worked are kept: yes", self.run_command("status")[1])

    def test_the_new_commands_are_in_the_help(self):
        for word in ("helped", "not-helped", "feedback", "notes", "note NAME", "forget NAME", "keep_notes=yes|no"):
            self.assertIn(word, cli.USAGE)


if __name__ == "__main__":
    unittest.main()
