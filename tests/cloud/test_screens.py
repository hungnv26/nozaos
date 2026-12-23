"""Tests for nozaos_cloud.screens: the windows. kdialog itself is a
stand-in; what is checked is what the windows are asked to show and what
the answers lead to."""

import time

import support
from nozaos_cloud import drives, providers, screens


class Windows(support.CloudTestCase):
    """screens.kdialog replaced by a list of answers, given out in order."""

    def setUp(self):
        super().setUp()
        self.with_places()
        self.shown = []
        self.answers = []

        def kdialog(*arguments):
            self.shown.append(list(arguments))
            return self.answers.pop(0) if self.answers else (False, "")

        patch = support.mock.patch.object(screens, "kdialog", kdialog)
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_first_window_says_what_this_is_not(self):
        self.assertIsNone(screens.first_window([]))
        kind, text, *options = self.shown[0]
        self.assertEqual(kind, "--menu")
        for words in ("fetched when you open them", "not a full copy", "never sees your password",
                      "rclone", "slow it down"):
            self.assertIn(words, text)
        self.assertEqual(options, ["connect:onedrive", "Connect OneDrive (Microsoft)",
                                   "connect:google", "Connect Google Drive (Google)",
                                   "connect:dropbox", "Connect Dropbox"])

    def test_the_first_window_lists_the_drives_and_how_they_are(self):
        cloud = drives.Cloud()
        cloud.connect("onedrive")
        cloud.unmount("onedrive")
        self.answers = [(True, "drive:onedrive")]
        self.assertEqual(screens.first_window(cloud.list()), "drive:onedrive")
        _kind, text, *options = self.shown[0]
        self.assertIn("• OneDrive: Turned off.", text)
        self.assertEqual(options[:2], ["drive:onedrive", "OneDrive"])

    def test_connecting_asks_first_and_offers_the_folder_after(self):
        self.answers = [(True, ""), (False, "")]
        with support.mock.patch.object(screens, "browser_wait", lambda *_: support.mock.MagicMock()):
            screens.connect(drives.Cloud(), "onedrive")
        self.assertEqual([window[0] for window in self.shown], ["--yesno", "--yesno"])
        self.assertIn("Microsoft", self.shown[0][1])
        self.assertIn("never sees your password", self.shown[0][1])
        self.assertIn("work or school", self.shown[0][1])
        self.assertIn("OneDrive is connected", self.shown[1][1])
        self.assertEqual([drive.name for drive in drives.load()], ["onedrive"])

    def test_saying_no_connects_nothing(self):
        self.answers = [(False, "")]
        screens.connect(drives.Cloud(), "dropbox")
        self.assertEqual(drives.load(), [])
        self.assertEqual(self.calls(), [])

    def test_a_failed_sign_in_is_told_in_plain_words(self):
        self.behave(sign_in="denied")
        self.answers = [(True, "")]
        with support.mock.patch.object(screens, "browser_wait", lambda *_: support.mock.MagicMock()):
            screens.connect(drives.Cloud(), "dropbox")
        kind, text = self.shown[-1][:2]
        self.assertEqual(kind, "--sorry")
        self.assertIn("Dropbox could not be connected.", text)
        self.assertIn("access was not allowed", text)
        self.assertNotIn("access_denied", text)

    def test_google_drive_is_sent_to_settings(self):
        self.answers = [(True, "")]
        screens.connect(drives.Cloud(), "google")
        self.assertIn("Online Accounts", self.shown[0][1])
        self.assertEqual(self.wait_for_call("kcmshell6"), [["kcmshell6", "kcm_kaccounts"]])
        self.assertEqual(self.calls("rclone"), [])

    def test_which_drive_of_several(self):
        choices = [("id-1", "Documents (documentLibrary)"), ("id-2", "OneDrive (business)")]
        self.answers = [(True, "id-2"), (True, "something else"), (False, "")]
        self.assertEqual(screens.pick_drive(choices, "id-2"), "id-2")
        self.assertEqual(self.shown[0][2:], ["id-1", "Documents (documentLibrary)", "off", "id-2", "OneDrive (business)", "on"])
        self.assertIsNone(screens.pick_drive(choices, "id-2"))
        self.assertIsNone(screens.pick_drive(choices, "id-2"))

    def test_disconnecting_asks_and_says_nothing_in_the_cloud_is_deleted(self):
        cloud = drives.Cloud()
        status = cloud.connect("dropbox")
        self.answers = [(False, "")]
        screens.disconnect(cloud, status)
        self.assertIn("Nothing in the cloud is deleted", self.shown[0][1])
        self.assertEqual(len(drives.load()), 1)
        self.answers = [(True, "")]
        screens.disconnect(cloud, status)
        self.assertEqual(drives.load(), [])

    def test_disconnecting_with_files_on_their_way_up_asks_again(self):
        cloud = drives.Cloud()
        status = cloud.connect("dropbox")
        note = self.home / ".cache" / "nozaos-cloud" / "dropbox" / "vfsMeta" / "dropbox" / "letter.odt"
        note.parent.mkdir(parents=True)
        note.write_text('{"Dirty": true}')
        self.answers = [(True, ""), (False, "")]
        screens.disconnect(cloud, status)
        self.assertIn("letter.odt", self.shown[1][1])
        self.assertEqual(len(drives.load()), 1)
        self.answers = [(True, ""), (True, "")]
        screens.disconnect(cloud, status)
        self.assertEqual(drives.load(), [])

    def test_a_drives_own_menu(self):
        cloud = drives.Cloud()
        status = cloud.connect("onedrive")
        self.answers = [(True, "off")]
        screens.drive_window(cloud, status)
        self.assertEqual(self.shown[0][2:], ["open", "Open in Files", "off", "Turn off", "again", "Connect again",
                                             "disconnect", "Disconnect"])
        (now,) = cloud.list()
        self.assertFalse(now["mounted"])
        self.shown.clear()
        self.answers = [(True, "on")]
        screens.drive_window(cloud, now)
        self.assertIn("Turn on", self.shown[0])
        self.assertTrue(cloud.list()[0]["mounted"])

    def test_no_window_names_a_maker_other_than_in_plain_text(self):
        for provider in providers.OFFERED:
            self.assertIn(provider.product, provider.label())
        self.assertEqual(screens.ICON, "folder-cloud")


class Waiting(support.CloudTestCase):
    def test_closing_the_window_is_stop_waiting(self):
        self.behave(window="closed")
        with screens.browser_wait("OneDrive", "Microsoft") as stop:
            end = time.monotonic() + 10
            while not stop() and time.monotonic() < end:
                time.sleep(0.05)
            self.assertTrue(stop())
        (call,) = self.calls("kdialog")
        self.assertIn("--msgbox", call)
        self.assertIn("Microsoft", call[call.index("--msgbox") + 1])

    def test_the_window_goes_away_when_the_sign_in_is_done(self):
        started = time.monotonic()
        with screens.browser_wait("Dropbox", "Dropbox") as stop:
            time.sleep(0.3)
            self.assertFalse(stop())
        self.assertLess(time.monotonic() - started, 8)


if __name__ == "__main__":
    support.unittest.main()
