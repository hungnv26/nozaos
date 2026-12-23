"""Tests for the command nozaos-cloud-drives, run as a program of its own
with the stand-ins for rclone and systemd on PATH."""

import json
import os

import support

ONEDRIVE = "nozaos-cloud@onedrive.service"


class TheCommand(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()

    def test_connect_list_turn_off_and_on_disconnect(self):
        code, out, err = self.run_command("--connect", "onedrive")
        self.assertEqual(code, 0, err)
        status = json.loads(out)
        self.assertEqual((status["name"], status["mounted"], status["place"]), ("onedrive", True, str(self.home / "OneDrive")))
        self.assertIn("browser", err)

        code, out, err = self.run_command("--list")
        self.assertEqual(code, 0, err)
        (listed,) = json.loads(out)["drives"]
        self.assertEqual(listed, status)
        self.assertEqual(sorted(listed), ["maker", "message", "mounted", "name", "place", "problem", "provider",
                                          "starts_at_login", "state", "title", "via"])

        code, out, err = self.run_command("--unmount", "onedrive")
        self.assertEqual((code, json.loads(out)["mounted"], json.loads(out)["state"]), (0, False, "off"))
        code, out, err = self.run_command("--mount", "onedrive")
        self.assertEqual((code, json.loads(out)["mounted"]), (0, True))

        code, out, err = self.run_command("--disconnect", "onedrive")
        self.assertEqual((code, out), (0, ""))
        self.assertIn("Nothing in the cloud was deleted", err)
        self.assertEqual(json.loads(self.run_command("--list")[1]), {"drives": []})

    def test_nothing_it_prints_holds_a_secret(self):
        printed = ""
        for arguments in (["--connect", "onedrive"], ["--list"], ["--reconnect", "onedrive"], ["--unmount", "onedrive"],
                          ["--mount", "onedrive"], ["--disconnect", "onedrive", "--dry-run"], ["--disconnect", "onedrive"]):
            code, out, err = self.run_command(*arguments)
            self.assertEqual(code, 0, err)
            printed += out + err
        self.behave(sign_in="denied")
        code, out, err = self.run_command("--connect", "dropbox")
        self.assertEqual(code, 1)
        printed += out + err
        self.assertNotIn(support.TOKEN, printed)
        self.assertNotIn(support.ONE_TIME, printed)
        self.assertNotIn("access_token", printed)
        self.assertNotIn("127.0.0.1", printed)

    def test_a_failed_sign_in_is_said_in_plain_words(self):
        self.behave(sign_in="no_network")
        code, out, err = self.run_command("--connect", "dropbox")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("no connection to the internet", err)
        self.assertNotIn("dial tcp", err)
        self.assertEqual(json.loads(self.run_command("--list")[1]), {"drives": []})

    def test_files_not_uploaded_yet_need_force(self):
        self.run_command("--connect", "onedrive")
        note = self.home / ".cache" / "nozaos-cloud" / "onedrive" / "vfsMeta" / "onedrive" / "letter.odt"
        note.parent.mkdir(parents=True)
        note.write_text(json.dumps({"Dirty": True}))
        code, out, err = self.run_command("--disconnect", "onedrive")
        self.assertEqual(code, 1)
        self.assertIn("letter.odt", err)
        self.assertIn("--force", err)
        self.assertEqual(len(json.loads(self.run_command("--list")[1])["drives"]), 1)
        self.assertEqual(self.run_command("--disconnect", "onedrive", "--force")[0], 0)

    def test_google_drive_opens_the_settings_page(self):
        code, out, err = self.run_command("--connect", "google")
        self.assertEqual(code, 0, err)
        self.assertEqual((json.loads(out)["via"], json.loads(out)["place"]), ("kde", "gdrive:/"))
        self.assertNotIn("browser", err)
        self.assertEqual(self.wait_for_call("kcmshell6"), [["kcmshell6", "kcm_kaccounts"]])
        self.assertEqual(self.calls("rclone"), [])

    def test_what_it_does_not_understand(self):
        for arguments, code, word in (
            (["--connect", "icloud"], 1, "icloud"),
            (["--mount", "nosuch"], 1, "nosuch"),
            (["--disconnect", "nosuch"], 1, "nosuch"),
            (["--list", "--connect", "onedrive"], 2, "--list, --connect"),
            (["--dry-run"], 2, "--connect onedrive"),
            (["--connect"], 2, "expected one argument"),
        ):
            with self.subTest(arguments=arguments):
                got, out, err = self.run_command(*arguments)
                self.assertEqual((got, out), (code, ""))
                self.assertIn(word, err)
        self.assertEqual([call for call in self.calls() if call[:2] != ["rclone", "listremotes"]], [])

    def test_help_names_every_option(self):
        code, out, _err = self.run_command("--help")
        self.assertEqual(code, 0)
        for option in ("--list", "--connect", "--reconnect", "--mount", "--unmount", "--disconnect", "--open",
                       "--force", "--dry-run"):
            self.assertIn(option, out)
        self.assertIn("no password", out)

    def test_without_kdialog_the_windows_say_so(self):
        (self.bin / "kdialog").unlink()
        code, _out, err = self.run_command(PATH=str(self.bin) + os.pathsep + os.path.dirname(support.sys.executable))
        self.assertEqual(code, 1)
        self.assertIn("kdialog", err)


class DryRun(support.CloudTestCase):
    def setUp(self):
        super().setUp()
        self.with_places()

    def everything(self):
        return {str(path.relative_to(self.home)): path.read_bytes() for path in sorted(self.home.rglob("*")) if path.is_file()}

    def test_connect_prints_the_commands_and_runs_none(self):
        before = self.everything()
        code, out, err = self.run_command("--connect", "onedrive", "--dry-run")
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(lines[0], f"rclone config create onedrive onedrive --non-interactive --config {self.conf}")
        self.assertIn(f"systemctl --user enable --now {ONEDRIVE}", lines)
        self.assertTrue(all(line.startswith(("rclone ", "systemctl ", "#")) for line in lines), lines)
        self.assertEqual(self.everything(), before)
        self.assertFalse((self.home / "OneDrive").exists())
        self.assertEqual([call for call in self.calls() if call[0] == "rclone" or "enable" in call], [])

    def test_a_folder_with_a_space_is_printed_the_way_a_shell_takes_it(self):
        self.run_command("--connect", "onedrive")
        code, out, _err = self.run_command("--connect", "onedrive", "--dry-run")
        self.assertIn("rclone config create onedrive-2 onedrive --non-interactive", out)
        self.assertIn("OneDrive 2", out)

    def test_disconnect_and_the_rest(self):
        self.run_command("--connect", "onedrive")
        before = self.everything()
        self.forget_calls()
        expected = {
            "--disconnect": [f"systemctl --user disable --now {ONEDRIVE}", f"rclone config delete onedrive --config {self.conf}"],
            "--unmount": [f"systemctl --user disable --now {ONEDRIVE}"],
            "--mount": [f"systemctl --user enable --now {ONEDRIVE}"],
            "--reconnect": [f"rclone config update onedrive --non-interactive --config {self.conf}",
                            f"systemctl --user stop {ONEDRIVE}", f"systemctl --user enable --now {ONEDRIVE}"],
            "--open": [f"xdg-open {self.home / 'OneDrive'}"],
        }
        for option, commands in expected.items():
            with self.subTest(option=option):
                code, out, err = self.run_command(option, "onedrive", "--dry-run")
                self.assertEqual(code, 0, err)
                self.assertEqual([line for line in out.splitlines() if not line.startswith("#")], commands)
        self.assertEqual(self.everything(), before)
        self.assertEqual([call for call in self.calls() if call[:2] != ["rclone", "listremotes"]
                          and "show" not in call and call[0] != "journalctl"], [])
        self.assertTrue(json.loads(self.run_command("--list")[1])["drives"][0]["mounted"])


class StandIn(support.CloudTestCase):
    """The drive tests/cloud/try-local-mount.sh connects: a folder shown
    through rclone's "alias" kind, which needs no account."""

    def test_it_is_only_there_when_asked_for(self):
        self.with_places()
        code, _out, err = self.run_command("--connect", "try")
        self.assertEqual(code, 1)
        self.assertIn("try", err)
        source = self.folder / "source"
        source.mkdir()
        code, out, err = self.run_command("--connect", "try", NOZAOS_CLOUD_STAND_IN=str(source))
        self.assertEqual(code, 0, err)
        status = json.loads(out)
        self.assertEqual((status["name"], status["place"], status["mounted"]),
                         ("try", str(self.home / "Cloud drive test"), True))
        self.assertIn(["rclone", "config", "create", "try", "alias", "remote", str(source), "--non-interactive",
                       "--config", str(self.conf)], self.calls("rclone"))
        self.assertEqual(self.run_command("--disconnect", "try")[0], 0)


if __name__ == "__main__":
    support.unittest.main()
