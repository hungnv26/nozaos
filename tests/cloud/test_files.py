"""Tests for the files that go with the program: the unit that shows a
drive as a folder and the entry in the start menu. They are read as text;
tests/cloud/try-local-mount.sh runs the unit for real on a PC."""

import configparser
import re

import support
from nozaos_cloud import drives, places, where


class TheUnit(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.text = support.UNIT.read_text(encoding="utf-8")
        # ExecStart with its continuation lines, as one line.
        joined = re.sub(r"\\\n\s*", " ", self.text)
        self.lines = [line for line in joined.splitlines() if line and not line.startswith("#")]
        self.start = next(line for line in self.lines if line.startswith("ExecStart="))

    def test_it_is_named_as_the_program_names_it(self):
        self.assertEqual(support.UNIT.name, drives.unit("X").replace("X", ""))

    def test_rclone_is_given_this_programs_own_files(self):
        self.assertTrue(self.start.startswith('ExecStart=/usr/bin/rclone mount %i: "%h/${NOZAOS_CLOUD_FOLDER}" '))
        self.assertIn(" --config %E/nozaos-cloud/rclone.conf ", self.start)
        self.assertIn(" --cache-dir %C/nozaos-cloud/%i ", self.start)
        self.assertIn("EnvironmentFile=%E/nozaos-cloud/%i.env", self.lines)
        # The same places, as the program spells them.
        self.assertEqual(where.rclone_conf(), self.home / ".config" / "nozaos-cloud" / "rclone.conf")
        self.assertEqual(where.env_file("x"), self.home / ".config" / "nozaos-cloud" / "x.env")
        self.assertEqual(where.cache_folder("x"), self.home / ".cache" / "nozaos-cloud" / "x")

    def test_files_are_fetched_when_opened_within_limits(self):
        for option in ("--vfs-cache-mode full", "--vfs-cache-max-size 2G", "--dir-cache-time 30m", "--poll-interval 1m"):
            self.assertIn(option, self.start)

    def test_nothing_that_opens_the_drive_to_others_or_hides_files(self):
        for option in ("--allow-other", "--allow-root", "--allow-non-empty", "--rc", "--log-file", "-vv", "--dump"):
            self.assertNotIn(option, self.text)

    def test_it_waits_for_the_folder_and_cleans_up_after_itself(self):
        self.assertIn("Type=notify", self.lines)
        self.assertIn('ExecStop=-/usr/bin/fusermount3 -u "%h/${NOZAOS_CLOUD_FOLDER}"', self.lines)
        self.assertIn('ExecStopPost=-/usr/bin/fusermount3 -q -u -z "%h/${NOZAOS_CLOUD_FOLDER}"', self.lines)
        self.assertIn('ExecStopPost=-/usr/bin/chmod 500 "%h/${NOZAOS_CLOUD_FOLDER}"', self.lines)
        self.assertIn('ExecStartPre=/usr/bin/chmod 700 "%h/${NOZAOS_CLOUD_FOLDER}"', self.lines)

    def test_it_comes_back_after_a_fault_and_at_sign_in(self):
        for line in ("Restart=on-failure", "StartLimitIntervalSec=0", "SuccessExitStatus=143", "WantedBy=default.target"):
            self.assertIn(line, self.lines)

    def test_every_line_is_a_setting_systemd_knows(self):
        known = {"Description", "Documentation", "ConditionPathExists", "StartLimitIntervalSec", "Type",
                 "EnvironmentFile", "ExecStartPre", "ExecStart", "ExecStop", "ExecStopPost", "SuccessExitStatus",
                 "Restart", "RestartSec", "RestartSteps", "RestartMaxDelaySec", "TimeoutStartSec", "TimeoutStopSec",
                 "WantedBy"}
        for line in self.lines:
            if not line.startswith("["):
                self.assertIn(line.split("=", 1)[0], known, line)
        self.assertEqual([line for line in self.lines if line.startswith("[")], ["[Unit]", "[Service]", "[Install]"])


class TheMenuEntry(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        parser = configparser.RawConfigParser(strict=True)
        parser.optionxform = str
        parser.read_string(support.LAUNCHER.read_text(encoding="utf-8"))
        self.entry = parser["Desktop Entry"]

    def test_names_in_both_languages(self):
        self.assertEqual(self.entry["Name"], "Cloud drives")
        self.assertEqual(self.entry["Name[vi]"], "Ổ đĩa đám mây")
        for key in ("GenericName", "Comment", "Keywords"):
            self.assertTrue(self.entry[key] and self.entry[key + "[vi]"])

    def test_it_starts_the_program_with_a_plain_icon(self):
        self.assertEqual(self.entry["Exec"], support.COMMAND.name)
        self.assertEqual(self.entry["Categories"], "Network;Utility;")
        # A plain cloud folder from the desktop's own icons, in the menu
        # and in the sidebar: never a maker's logo. The one in the menu has a
        # name of its own, because the Minimal look puts apps on tiles.
        self.assertEqual(self.entry["Icon"], "nozaos-cloud-drives")
        icons = support.REPO / "system_files/usr/share/icons/NozaOS"
        self.assertEqual((icons / "apps/scalable/nozaos-cloud-drives.svg").read_text(),
                         (icons / "places/scalable/folder-cloud.svg").read_text())
        self.assertEqual(places.ICON, "folder-cloud")

    def test_the_program_can_be_run(self):
        self.assertTrue(support.COMMAND.read_text().startswith("#!/usr/bin/python3\n"))
        self.assertEqual(support.mode(support.COMMAND) & 0o111, 0o111)


if __name__ == "__main__":
    support.unittest.main()
