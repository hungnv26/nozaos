"""Tests for nozaos_report.health: the small note after an update.

Off unless the person switched it on; shown and agreed to before it goes;
once per version; and nothing in it that tells one PC from another.
"""

import json
import re
import unittest

import support
from nozaos_report import config, health, report

OLD = {"version": "0.1", "built": "2026-12-20T04:00:00Z", "variant": "standard"}
NEW = {"version": "0.1", "built": "2026-12-23T04:26:40Z", "variant": "standard"}  # what FakeSystem runs


class Asked:
    """Stands in for the screen that shows the note and asks."""

    def __init__(self, answer):
        self.answer, self.shown = answer, []

    def __call__(self, text, address):
        self.shown.append((text, address))
        return self.answer


class TheNote(unittest.TestCase):
    def test_what_it_says(self):
        self.assertEqual(health.note(NEW, health.UPDATED),
                         "NozaOS health note, format 1\nVersion: 0.1 (2026-12-23)\nVariant: standard\nResult: updated\n")
        self.assertEqual(health.note({"version": "0.2", "built": "", "variant": "nvidia"}, health.WENT_BACK),
                         "NozaOS health note, format 1\nVersion: 0.2\nVariant: nvidia\nResult: went back\n")

    def test_nothing_that_tells_one_pc_from_another(self):
        system = support.FakeSystem()
        text = health.note(health.current(system), health.UPDATED)
        self.assertEqual(len(text.splitlines()), 4)
        for personal in support.PERSONAL + [support.USER + " ", "LENOVO", "X280", "i5", "vi_VN", "04:26", "1798000000"]:
            self.assertNotIn(personal, text)
        self.assertIsNone(re.search(r"[0-9a-f]{8,}", text), "something that looks like an id")
        # Only what says which NozaOS this is was read.
        self.assertEqual(sorted(set(system.read_paths)), ["/etc/os-release", "/usr/share/nozaos/variant"])
        self.assertEqual(sorted({command[0] for command in system.ran}), ["bootc", "rpm-ostree"])

    def test_two_pcs_on_one_version_send_the_same_bytes(self):
        other = support.FakeSystem(who=("linh", "Trần Thị Linh", ["/var/home/linh"]), host="may-cua-linh")
        other.files["/sys/class/dmi/id/sys_vendor"] = "Dell Inc.\n"
        self.assertEqual(health.note(health.current(support.FakeSystem()), health.UPDATED),
                         health.note(health.current(other), health.UPDATED))


class WhatHappened(unittest.TestCase):
    def test_by_the_day_it_was_built(self):
        self.assertEqual(health.what_happened({"seen": OLD}, NEW), health.UPDATED)
        self.assertEqual(health.what_happened({"seen": NEW}, OLD), health.WENT_BACK)
        self.assertIsNone(health.what_happened({"seen": NEW}, dict(NEW)))

    def test_a_new_pc_has_not_been_updated(self):
        self.assertIsNone(health.what_happened({}, NEW))
        self.assertIsNone(health.what_happened({"seen": "nonsense"}, NEW))

    def test_by_version_when_the_day_is_not_known(self):
        blind = {"version": "0.10", "built": "", "variant": "standard"}
        self.assertEqual(health.what_happened({"seen": {"version": "0.9", "built": "", "variant": "standard"}}, blind),
                         health.UPDATED)
        self.assertEqual(health.what_happened({"seen": blind}, {"version": "0.9", "built": "", "variant": "standard"}),
                         health.WENT_BACK)
        # The day could be read last time and cannot now: not a change.
        self.assertIsNone(health.what_happened({"seen": NEW}, dict(NEW, built="")))

    def test_the_other_variant_counts_as_an_update(self):
        self.assertEqual(health.what_happened({"seen": NEW}, dict(NEW, variant="nvidia", built="")), health.UPDATED)


class Running(support.ReportTestCase):
    def setUp(self):
        super().setUp()
        self.state = self.home / "state.json"
        self.system = support.FakeSystem()

    def seen(self, what):
        health.save_state({"seen": what}, self.state)

    def run_note(self, answer=True, address="http://127.0.0.1:9", switched_on=True):
        asked = Asked(answer)
        with support.network() as seen:
            done = health.run(asked, self.system, address=address, switched_on=switched_on, path=self.state)
        return done, asked, seen

    def test_off_by_default(self):
        self.assertFalse(config.health_note_on())
        self.seen(OLD)
        asked = Asked(True)
        with support.network() as seen:
            done, text = health.run(asked, self.system, address="http://127.0.0.1:9", path=self.state)
        self.assertEqual((done, text), (health.OFF, ""))
        self.assertEqual(asked.shown, [])
        self.assertNoConnection(seen)

    def test_switched_off_means_no_connection(self):
        self.seen(OLD)
        (done, _text), asked, seen = self.run_note(switched_on=False)
        self.assertEqual(done, health.OFF)
        self.assertEqual(asked.shown, [])
        self.assertNoConnection(seen)
        # And the update is not saved up for the day it is switched on.
        (done, _text), asked, seen = self.run_note(switched_on=True)
        self.assertEqual(done, health.NOTHING_NEW)
        self.assertNoConnection(seen)

    def test_no_address_means_no_connection(self):
        self.seen(OLD)
        (done, _text), asked, seen = self.run_note(address="")
        self.assertEqual(done, health.NO_ADDRESS)
        self.assertEqual(asked.shown, [])
        self.assertNoConnection(seen)

    def test_as_nozaos_ships_nothing_is_sent_even_when_switched_on(self):
        config.set_health_note(True)
        self.assertTrue(config.health_note_on())
        self.seen(OLD)
        asked = Asked(True)
        with support.network() as seen:  # the address comes from the (empty) settings
            done, _text = health.run(asked, self.system, path=self.state)
        self.assertEqual(done, health.NO_ADDRESS)
        self.assertNoConnection(seen)

    def test_the_first_look_and_no_change_send_nothing(self):
        (done, _text), asked, seen = self.run_note()
        self.assertEqual(done, health.FIRST)
        (done, _text), asked, seen = self.run_note()
        self.assertEqual(done, health.NOTHING_NEW)
        self.assertEqual(asked.shown, [])
        self.assertNoConnection(seen)

    def test_no_means_no_connection(self):
        self.seen(OLD)
        (done, text), asked, seen = self.run_note(answer=False)
        self.assertEqual(done, health.DECLINED)
        self.assertEqual(asked.shown, [(text, "http://127.0.0.1:9")])
        self.assertNoConnection(seen)
        # Not asked a second time for the same update.
        (done, _text), asked, seen = self.run_note(answer=True)
        self.assertEqual((done, asked.shown), (health.NOTHING_NEW, []))

    def test_yes_sends_exactly_what_was_shown_and_once(self):
        self.seen(OLD)
        with support.running_receiver(self.home / "received") as (address, folder, server):
            asked = Asked(True)
            done, text = health.run(asked, self.system, address=address, switched_on=True, path=self.state)
            self.assertEqual(done, health.SENT)
            self.assertEqual(asked.shown, [(text, address)])
            self.assertEqual(text, health.note(NEW, health.UPDATED))
            counts = json.loads((folder / "health.json").read_text())
            self.assertEqual(counts, {"0.1 (2026-12-23)": {"standard": {"updated": 1}}})
            # The receiver kept the count and nothing else.
            self.assertEqual(sorted(path.name for path in folder.rglob("*") if path.is_file()), ["health.json"])
            # Asked again at the next sign-in: nothing more goes.
            done, _text = health.run(asked, self.system, address=address, switched_on=True, path=self.state)
            self.assertEqual(done, health.NOTHING_NEW)
            # Seen as changed once more (the state was lost): still once per version.
            state = health.load_state(self.state)
            state["seen"] = OLD
            health.save_state(state, self.state)
            done, _text = health.run(asked, self.system, address=address, switched_on=True, path=self.state)
            self.assertEqual(done, health.ALREADY)
            self.assertEqual(len(server.log), 1)
            self.assertEqual(json.loads((folder / "health.json").read_text()), counts)

    def test_going_back_is_said(self):
        self.seen(dict(NEW, built="2026-12-30T00:00:00Z"))
        with support.running_receiver(self.home / "received") as (address, folder, _server):
            done, text = health.run(Asked(True), self.system, address=address, switched_on=True, path=self.state)
            self.assertEqual(done, health.SENT)
            self.assertIn("Result: went back", text)
            self.assertEqual(json.loads((folder / "health.json").read_text()),
                             {"0.1 (2026-12-23)": {"standard": {"went back": 1}}})

    def test_agreed_but_no_network_is_tried_again_without_asking_twice(self):
        self.seen(OLD)
        (done, text), asked, _seen = self.run_note()  # nothing listens on port 9
        self.assertEqual(done, health.WAITING)
        self.assertEqual(len(asked.shown), 1)
        with support.running_receiver(self.home / "received") as (address, folder, _server):
            asked = Asked(False)  # would say no, and is not asked
            done, again = health.run(asked, self.system, address=address, switched_on=True, path=self.state)
            self.assertEqual((done, again, asked.shown), (health.SENT, text, []))
            self.assertEqual(json.loads((folder / "health.json").read_text()),
                             {"0.1 (2026-12-23)": {"standard": {"updated": 1}}})
        self.assertNotIn("waiting", health.load_state(self.state))

    def test_waiting_ends(self):
        self.seen(OLD)
        for _attempt in range(health.RETRIES):
            (done, _text), _asked, _seen = self.run_note()
            self.assertEqual(done, health.WAITING)
        self.assertNotIn("waiting", health.load_state(self.state))
        (done, _text), asked, seen = self.run_note()
        self.assertEqual(done, health.NOTHING_NEW)
        self.assertNoConnection(seen)

    def test_a_waiting_note_is_dropped_when_switched_off(self):
        self.seen(OLD)
        self.run_note()
        (done, _text), asked, seen = self.run_note(switched_on=False)
        self.assertEqual(done, health.OFF)
        self.assertNoConnection(seen)
        self.assertNotIn("waiting", health.load_state(self.state))

    def test_what_is_remembered_holds_no_id(self):
        self.seen(OLD)
        self.run_note(answer=False)
        self.assertEqual(json.loads(self.state.read_text()), {"seen": NEW})

    def test_dry_run_sends_and_writes_nothing(self):
        self.seen(OLD)
        before = self.state.read_bytes()
        with support.network() as seen:
            found = health.dry_run(self.system, address="http://127.0.0.1:9", switched_on=True, path=self.state)
        self.assertNoConnection(seen)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(found, {"switched_on": True, "address": "http://127.0.0.1:9", "happened": health.UPDATED,
                                 "first": False, "note": health.note(NEW, health.UPDATED), "would_send": True})
        self.assertFalse(health.dry_run(self.system, address="", switched_on=True, path=self.state)["would_send"])
        self.assertFalse(health.dry_run(self.system, address="http://127.0.0.1:9", switched_on=False, path=self.state)["would_send"])


class TheSwitch(support.ReportTestCase):
    def test_on_and_off(self):
        self.assertFalse(config.health_note_on())
        config.set_health_note(True)
        self.assertTrue(config.health_note_on())
        self.assertEqual(config.user_file(), self.home / ".config" / "nozaos" / "report.conf")
        config.user_file().write_text("# mine\nother = 1\nhealth_note = on\n", encoding="utf-8")
        config.set_health_note(False)
        self.assertFalse(config.health_note_on())
        self.assertEqual(config.user_file().read_text(encoding="utf-8"), "# mine\nother = 1\nhealth_note = off\n")

    def test_a_person_cannot_set_the_address(self):
        """The address is the system's; a line in the person's own file
        (or anyone who can write there) does not count."""
        config.user_file().parent.mkdir(parents=True)
        config.user_file().write_text("address = https://elsewhere.example\nhealth_note = on\n", encoding="utf-8")
        self.assertEqual(config.address(), "")

    def test_where_the_state_is(self):
        self.assertEqual(health.state_file(), self.home / ".local" / "state" / "nozaos" / "report-health.json")
        self.assertEqual(health.load_state(), {})

    def test_the_two_addresses(self):
        self.assertEqual(report.endpoint("https://nozaos.example/api/", "health"), "https://nozaos.example/api/health")


if __name__ == "__main__":
    unittest.main()
