"""Tests for nozaos_cloud.drives: connecting a drive, turning it on and
off, disconnecting it, and the list."""

import json
import os
import sqlite3

import support
from nozaos_cloud import drives, places, tools, words

ONEDRIVE = "nozaos-cloud@onedrive.service"


def changing(calls):
    """The calls that change something: all but the questions."""
    return [call for call in calls if call[:2] != ["rclone", "listremotes"] and "show" not in call and call[0] != "journalctl"]


class Connecting(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()
        self.cloud = drives.Cloud()

    def test_onedrive_from_nothing_to_a_folder_in_files(self):
        status = self.cloud.connect("onedrive")
        self.assertEqual((status["name"], status["title"], status["maker"], status["via"]),
                         ("onedrive", "OneDrive", "Microsoft", "rclone"))
        self.assertEqual(status["place"], str(self.home / "OneDrive"))
        self.assertEqual((status["mounted"], status["starts_at_login"], status["state"], status["problem"]),
                         (True, True, "on", ""))
        # The unit is switched on for this drive, now and at every sign-in.
        self.assertIn(["systemctl", "--user", "enable", "--now", ONEDRIVE], self.calls("systemctl"))
        # What the unit reads to know the folder.
        self.assertEqual((self.conf.parent / "onedrive.env").read_text(), 'NOZAOS_CLOUD_FOLDER="OneDrive"\n')
        self.assertEqual(json.loads(self.state.read_text()),
                         {"drives": [{"name": "onedrive", "provider": "onedrive", "folder": "OneDrive", "title": "OneDrive"}]})
        self.assertIn(f'<bookmark href="{(self.home / "OneDrive").as_uri()}">', self.places.read_text())
        self.assertTrue(places.has("onedrive"))

    def test_nothing_secret_is_kept_outside_rclones_file(self):
        self.cloud.connect("onedrive")
        self.assertIn(support.TOKEN, self.conf.read_text())
        for path in self.home.rglob("*"):
            if path.is_file() and path != self.conf:
                self.assertNotIn(support.TOKEN, path.read_text(errors="replace"), path)
                self.assertNotIn(support.ONE_TIME, path.read_text(errors="replace"), path)
        self.assertEqual(support.mode(self.conf), 0o600)
        self.assertEqual(support.mode(self.conf.parent), 0o700)
        self.assertEqual(support.mode(self.state), 0o600)

    def test_a_second_account_gets_a_number(self):
        self.cloud.connect("onedrive")
        second = self.cloud.connect("onedrive")
        self.assertEqual((second["name"], second["title"], second["place"]),
                         ("onedrive-2", "OneDrive 2", str(self.home / "OneDrive 2")))
        self.assertIn(["systemctl", "--user", "enable", "--now", "nozaos-cloud@onedrive-2.service"], self.calls("systemctl"))
        self.assertEqual((self.conf.parent / "onedrive-2.env").read_text(), 'NOZAOS_CLOUD_FOLDER="OneDrive 2"\n')
        # A space in a folder's name, as an address.
        self.assertIn(f'href="{self.home.as_uri()}/OneDrive%202"', self.places.read_text())
        self.assertEqual([one["name"] for one in self.cloud.list()], ["onedrive", "onedrive-2"])
        self.assertTrue(all(one["mounted"] for one in self.cloud.list()))

    def test_a_folder_of_the_persons_own_is_left_alone(self):
        own = self.home / "Dropbox"
        own.mkdir()
        (own / "taxes.ods").write_text("mine")
        status = self.cloud.connect("dropbox")
        self.assertEqual((status["name"], status["place"]), ("dropbox", str(self.home / "Dropbox 2")))
        self.assertEqual((own / "taxes.ods").read_text(), "mine")

    def test_an_empty_folder_of_that_name_is_used(self):
        (self.home / "Dropbox").mkdir()
        self.assertEqual(self.cloud.connect("dropbox")["place"], str(self.home / "Dropbox"))

    def test_a_name_rclone_has_already_is_not_taken_again(self):
        self.conf.parent.mkdir(parents=True)
        self.conf.write_text("[onedrive]\ntype = onedrive\n\n")
        self.assertEqual(self.cloud.connect("onedrive")["name"], "onedrive-2")

    def test_a_sign_in_that_fails_leaves_nothing_behind(self):
        for how, problem in (("denied", words.REFUSED), ("no_network", words.NO_NETWORK), ("busy", words.WAITING)):
            with self.subTest(how=how):
                self.behave(sign_in=how)
                with self.assertRaises(drives.Trouble) as trouble:
                    self.cloud.connect("onedrive")
                self.assertEqual(trouble.exception.problem, problem)
                self.assertEqual(trouble.exception.text, words.text(problem, "OneDrive", "", "Microsoft"))
                self.assertIn(["rclone", "config", "delete", "onedrive", "--config", str(self.conf)], self.calls("rclone"))
                self.assertNotIn("[onedrive]", self.conf.read_text())
                self.assertEqual(drives.load(), [])
                self.assertFalse(places.has("onedrive"))
                self.assertFalse((self.home / "OneDrive").exists())
                self.assertEqual(self.calls("systemctl"), [])

    def test_giving_up_in_the_browser_leaves_nothing_behind(self):
        self.behave(sign_in="hang")
        with self.assertRaises(tools.Stopped):
            self.cloud.connect("dropbox", browser=lambda: support.mock.MagicMock(
                __enter__=lambda _self: (lambda: True), __exit__=lambda *_: False))
        self.assertNotIn("[dropbox]", self.conf.read_text())
        self.assertEqual(drives.load(), [])

    def test_a_drive_that_will_not_show_stays_connected_and_says_why(self):
        self.behave(start="fails", journal="CRITICAL: Failed to create file system: dial tcp: lookup x: no such host")
        with self.assertRaises(drives.Trouble) as trouble:
            self.cloud.connect("onedrive")
        self.assertEqual(trouble.exception.problem, words.NO_NETWORK)
        (status,) = self.cloud.list()
        self.assertEqual((status["mounted"], status["state"], status["problem"]), (False, "problem", words.NO_NETWORK))
        self.assertEqual(status["message"], words.text(words.NO_NETWORK))
        self.assertTrue(status["starts_at_login"])
        self.assertTrue(places.has("onedrive"))

    def test_a_provider_nobody_offers(self):
        with self.assertRaises(drives.Trouble) as trouble:
            self.cloud.connect("icloud")
        self.assertIn("onedrive, google, dropbox", trouble.exception.text)
        self.assertEqual(self.calls(), [])

    def test_only_setting_up_and_listing_is_ever_asked_of_rclone(self):
        self.cloud.connect("onedrive")
        self.cloud.connect("dropbox")
        self.cloud.list()
        self.cloud.unmount("onedrive")
        self.cloud.mount("onedrive")
        self.cloud.reconnect("dropbox")
        self.cloud.disconnect("onedrive")
        self.cloud.disconnect("dropbox")
        for call in self.calls("rclone"):
            self.assertIn(call[1:3], (["config", "create"], ["config", "update"], ["config", "delete"],
                                      ["listremotes", "--config"]), call)


class TheList(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()
        self.cloud = drives.Cloud()
        self.cloud.connect("onedrive")

    def test_no_drives(self):
        self.cloud.disconnect("onedrive")
        self.forget_calls()
        self.assertEqual(self.cloud.list(), [])
        self.assertEqual(self.calls(), [])

    def test_turned_off(self):
        status = self.cloud.unmount("onedrive")
        self.assertEqual((status["mounted"], status["starts_at_login"], status["state"], status["message"]),
                         (False, False, "off", "Turned off."))
        self.assertIn(["systemctl", "--user", "disable", "--now", ONEDRIVE], self.calls("systemctl"))
        # Still connected: the sign-in and the sidebar entry stay.
        self.assertIn("[onedrive]", self.conf.read_text())
        self.assertTrue(places.has("onedrive"))

    def test_turned_on_again(self):
        self.cloud.unmount("onedrive")
        status = self.cloud.mount("onedrive")
        self.assertEqual((status["mounted"], status["starts_at_login"], status["state"]), (True, True, "on"))

    def test_what_the_units_log_says_is_told_in_plain_words(self):
        self.cloud.unmount("onedrive")
        said = {
            words.NO_NETWORK: "CRITICAL: Failed to create file system for \"onedrive:\": dial tcp: lookup graph.microsoft.com: no such host",
            words.SIGN_IN: "CRITICAL: Failed to create file system: couldn't fetch token: invalid_grant: maybe token expired?",
            words.OTHER: "CRITICAL: Fatal error: something else",
        }
        for problem, line in said.items():
            with self.subTest(problem=problem):
                self.behave(start="fails", journal="Starting NozaOS cloud drive onedrive...\n" + line)
                with self.assertRaises(drives.Trouble):
                    self.cloud.mount("onedrive")
                (status,) = self.cloud.list()
                self.assertEqual((status["state"], status["problem"]), ("problem", problem))
                self.assertEqual(status["message"], words.text(problem, "OneDrive", status["place"], "Microsoft"))
        self.assertIn("Connect again", words.text(words.SIGN_IN))

    def test_still_starting(self):
        self.cloud.unmount("onedrive")
        self.behave(start="fails", journal="Starting NozaOS cloud drive onedrive...")
        with self.assertRaises(drives.Trouble):
            self.cloud.mount("onedrive")
        (status,) = self.cloud.list()
        self.assertEqual((status["state"], status["problem"], status["message"]), ("starting", "", "Starting…"))

    def test_a_sign_in_that_went_missing(self):
        self.conf.write_text("")
        (status,) = self.cloud.list()
        self.assertEqual((status["state"], status["problem"]), ("problem", words.GONE))

    def test_a_drive_that_stopped_answering_is_not_on(self):
        # rclone was killed: the kernel still lists the folder, nothing in
        # it can be read. Here: listed, and the folder is gone.
        self.cloud.unmount("onedrive")
        os.rmdir(self.home / "OneDrive")
        (self.box / "mountinfo").write_text(f"36 35 0:99 / {self.home}/OneDrive rw - fuse.rclone onedrive: rw\n")
        (status,) = self.cloud.list()
        self.assertFalse(status["mounted"])

    def test_a_home_folder_reached_through_a_link(self):
        # NozaOS: /home is a link to /var/home, and the kernel lists the
        # drive under the second name (seen on the X280, 2026-12-23: the
        # drive was connected and working, and listed as "starting").
        real = self.box / "var-home"
        real.mkdir()
        (real / "OneDrive").mkdir()
        link = self.box / "home-link"
        link.symlink_to(real)
        (self.box / "mountinfo").write_text(f"36 35 0:99 / {real}/OneDrive rw - fuse.rclone onedrive: rw\n")
        self.assertTrue(drives.showing(str(link / "OneDrive")))
        self.assertTrue(drives.in_list(str(link / "OneDrive")))
        self.assertFalse(drives.in_list(str(link / "Dropbox")))

    def test_a_folder_with_a_space_in_the_kernels_list(self):
        (self.box / "mountinfo").write_text("36 35 0:99 / /home/an/Google\\040Drive rw - fuse.rclone x: rw\n")
        self.assertEqual(drives.mounts(), {"/home/an/Google Drive"})

    def test_a_drives_file_someone_edited(self):
        self.state.write_text(json.dumps({"drives": [
            {"name": "../etc", "provider": "onedrive", "folder": "x"},
            {"name": "ok", "provider": "dropbox", "folder": "../../etc"},
            {"name": "bad", "provider": "dropbox", "folder": 'a"$(reboot)'},
            "nonsense",
            {"name": "fine", "provider": "dropbox", "folder": "Dropbox 2", "title": "Dropbox 2"},
        ]}))
        self.assertEqual([drive.name for drive in drives.load()], ["fine"])
        for text in ("", "{", "[]", '{"drives": 5}'):
            self.state.write_text(text)
            self.assertEqual(drives.load(), [])

    def test_a_name_that_is_not_connected(self):
        for call in (self.cloud.mount, self.cloud.unmount, self.cloud.disconnect, self.cloud.reconnect, self.cloud.open):
            with self.assertRaises(drives.Trouble) as trouble:
                call("nosuch")
            self.assertIn("nosuch", trouble.exception.text)


class TurningOn(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()
        self.cloud = drives.Cloud()
        self.cloud.connect("onedrive")
        self.cloud.unmount("onedrive")
        self.forget_calls()

    def test_off_the_folder_cannot_be_written_to(self):
        # The unit does this (ExecStopPost); the stand-in acts it out.
        self.assertEqual(support.mode(self.home / "OneDrive"), 0o500)

    def test_files_that_got_into_the_folder_stop_it_and_are_kept(self):
        folder = self.home / "OneDrive"
        os.chmod(folder, 0o700)
        (folder / "saved-while-off.txt").write_text("only here")
        with self.assertRaises(drives.Trouble) as trouble:
            self.cloud.mount("onedrive")
        self.assertEqual(trouble.exception.problem, words.NOT_EMPTY)
        self.assertIn(str(folder), trouble.exception.text)
        self.assertEqual(changing(self.calls()), [])
        self.assertEqual((folder / "saved-while-off.txt").read_text(), "only here")

    def test_the_sidebar_entry_comes_back_if_it_was_lost(self):
        places.remove("onedrive")
        self.cloud.mount("onedrive")
        self.assertTrue(places.has("onedrive"))

    def test_signing_in_again_restarts_the_drive(self):
        self.cloud.reconnect("onedrive")
        self.assertEqual([call[2] for call in self.calls("systemctl") if call[2] != "show"], ["stop", "enable"])
        self.assertTrue(self.cloud.list()[0]["mounted"])

    def test_a_sign_in_again_that_fails_keeps_the_drive(self):
        self.behave(sign_in="denied")
        with self.assertRaises(drives.Trouble) as trouble:
            self.cloud.reconnect("onedrive")
        self.assertEqual(trouble.exception.problem, words.REFUSED)
        self.assertIn(support.TOKEN, self.conf.read_text())
        self.assertEqual([drive.name for drive in drives.load()], ["onedrive"])
        self.assertNotIn("delete", [call[2] for call in self.calls("rclone")])


class Disconnecting(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()
        self.before = self.places.read_text()
        self.cloud = drives.Cloud()
        self.cloud.connect("onedrive")
        self.cache = self.home / ".cache" / "nozaos-cloud" / "onedrive"
        self.note("Documents/report.docx", dirty=False)
        self.forget_calls()

    def note(self, file, dirty):
        """What rclone keeps for a file it has fetched: the file and a note."""
        for kind, text in (("vfs", "content"), ("vfsMeta", json.dumps({"Size": 7, "Dirty": dirty}))):
            path = self.cache / kind / "onedrive" / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def test_everything_of_the_drive_leaves_this_pc(self):
        self.cloud.disconnect("onedrive")
        self.assertEqual(changing(self.calls()), [
            ["systemctl", "--user", "disable", "--now", ONEDRIVE],
            ["rclone", "config", "delete", "onedrive", "--config", str(self.conf)],
        ])
        self.assertNotIn(support.TOKEN, self.conf.read_text())
        self.assertNotIn("[onedrive]", self.conf.read_text())
        self.assertEqual(self.places.read_text(), self.before)
        self.assertFalse((self.conf.parent / "onedrive.env").exists())
        self.assertFalse((self.home / "OneDrive").exists())
        self.assertFalse(self.cache.exists())
        self.assertEqual(drives.load(), [])
        self.assertEqual(self.cloud.list(), [])

    def test_another_drive_is_not_touched(self):
        self.cloud.connect("dropbox")
        other = self.home / ".cache" / "nozaos-cloud" / "dropbox" / "vfs" / "dropbox" / "a.txt"
        other.parent.mkdir(parents=True)
        other.write_text("kept")
        self.cloud.disconnect("onedrive")
        self.assertEqual([one["name"] for one in self.cloud.list()], ["dropbox"])
        self.assertTrue(self.cloud.list()[0]["mounted"])
        self.assertIn("[dropbox]", self.conf.read_text())
        self.assertTrue(places.has("dropbox"))
        self.assertEqual(other.read_text(), "kept")

    def test_files_still_on_their_way_up_stop_it(self):
        self.note("Documents/letter.odt", dirty=True)
        self.note("new photo.jpg", dirty=True)
        with self.assertRaises(drives.NotUploaded) as waiting:
            self.cloud.disconnect("onedrive")
        self.assertEqual(waiting.exception.files, ["Documents/letter.odt", "new photo.jpg"])
        self.assertEqual(changing(self.calls()), [])
        self.assertTrue(self.cloud.list()[0]["mounted"])
        self.assertTrue((self.cache / "vfs" / "onedrive" / "new photo.jpg").exists())

    def test_unless_the_person_says_so(self):
        self.note("Documents/letter.odt", dirty=True)
        self.cloud.disconnect("onedrive", force=True)
        self.assertEqual(drives.load(), [])
        self.assertFalse(self.cache.exists())

    def test_a_sign_in_that_cannot_be_removed_is_not_called_removed(self):
        self.behave(delete="fails")
        with self.assertRaises(drives.Trouble):
            self.cloud.disconnect("onedrive")
        self.assertIn(support.TOKEN, self.conf.read_text())
        self.assertEqual([drive.name for drive in drives.load()], ["onedrive"])
        self.assertTrue(places.has("onedrive"))

    def test_a_folder_still_in_use_stops_it(self):
        self.behave(stop="busy")
        with self.assertRaises(drives.Trouble) as trouble:
            # The stand-in fusermount3 would free it; take that away too.
            (self.bin / "fusermount3").write_text("#!/bin/sh\nexit 1\n")
            self.cloud.disconnect("onedrive")
        self.assertIn("still in use", trouble.exception.text)
        self.assertIn(support.TOKEN, self.conf.read_text())
        self.assertEqual([drive.name for drive in drives.load()], ["onedrive"])
        self.assertTrue(self.cache.exists())

    def test_a_drive_the_unit_left_showing_is_freed(self):
        self.behave(stop="busy")
        self.cloud.unmount("onedrive")
        self.assertIn(["fusermount3", "-u", "-z", str(self.home / "OneDrive")], self.calls("fusermount3"))

    def test_files_in_the_folder_of_a_drive_that_is_off_are_kept(self):
        self.cloud.unmount("onedrive")
        folder = self.home / "OneDrive"
        os.chmod(folder, 0o700)
        (folder / "saved-while-off.txt").write_text("only here")
        self.cloud.disconnect("onedrive")
        self.assertEqual((folder / "saved-while-off.txt").read_text(), "only here")
        self.assertEqual(drives.load(), [])


class GoogleDrive(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()
        self.cloud = drives.Cloud()

    def accounts(self, rows):
        path = self.home / ".config" / "libaccounts-glib" / "accounts.db"
        path.parent.mkdir(parents=True, exist_ok=True)
        opened = sqlite3.connect(path)
        opened.execute("CREATE TABLE Accounts (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, provider TEXT, enabled INTEGER)")
        opened.executemany("INSERT INTO Accounts (name, provider, enabled) VALUES (?, ?, ?)", rows)
        opened.commit()
        opened.close()

    def test_it_goes_through_kdes_online_accounts_not_rclone(self):
        status = self.cloud.connect("google")
        self.assertEqual((status["name"], status["title"], status["maker"], status["via"], status["place"]),
                         ("google", "Google Drive", "Google", "kde", "gdrive:/"))
        self.assertEqual(self.wait_for_call("kcmshell6"), [["kcmshell6", "kcm_kaccounts"]])
        self.assertEqual(self.calls("rclone") + self.calls("systemctl"), [])
        self.assertIn('<bookmark href="gdrive:/">', self.places.read_text())
        self.assertFalse(self.conf.exists() and self.conf.read_text())

    def test_other_words_for_it(self):
        for word in ("drive", "gdrive", "Google"):
            self.assertEqual(self.cloud.connect(word)["name"], "google")
        self.assertEqual(len(drives.load()), 1)

    def test_whether_an_account_is_there(self):
        self.assertEqual(self.cloud.connect("google")["state"], "signed-out")
        self.accounts([("an@example.com", "google", 1), ("old@example.com", "google", 0), ("x", "nextcloud", 1)])
        (status,) = self.cloud.list()
        self.assertEqual(status["state"], "on")
        self.assertNotIn("example.com", json.dumps(status))

    def test_an_accounts_file_that_cannot_be_read(self):
        path = self.home / ".config" / "libaccounts-glib" / "accounts.db"
        path.parent.mkdir(parents=True)
        path.write_text("not a database")
        self.assertEqual(self.cloud.connect("google")["state"], "unknown")

    def test_there_is_nothing_to_turn_on_or_off(self):
        self.cloud.connect("google")
        for call in (self.cloud.mount, self.cloud.unmount):
            with self.assertRaises(drives.Trouble):
                call("google")
        self.assertEqual(self.calls("systemctl"), [])

    def test_disconnecting_takes_the_entry_out(self):
        before = self.places.read_text()
        self.cloud.connect("google")
        self.cloud.disconnect("google")
        self.assertEqual(self.places.read_text(), before)
        self.assertEqual(drives.load(), [])
        self.assertEqual(self.calls("rclone"), [])

    def test_opening_it(self):
        self.cloud.connect("google")
        self.assertTrue(self.cloud.open("google"))
        self.assertEqual(self.wait_for_call("dolphin"), [["dolphin", "gdrive:/"]])


class Opening(support.CloudTestCase):
    def test_a_folder_opens_in_files(self):
        self.with_places()
        cloud = drives.Cloud()
        cloud.connect("dropbox")
        self.assertTrue(cloud.open("dropbox"))
        self.assertEqual(self.wait_for_call("xdg-open"), [["xdg-open", str(self.home / "Dropbox")]])


if __name__ == "__main__":
    support.unittest.main()
