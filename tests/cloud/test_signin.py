"""Tests for nozaos_cloud.signin: rclone's sign-in, question by question."""

import contextlib
import io
import os
import time

import support
from nozaos_cloud import signin, tools, where, words


def steps(calls):
    """The rclone calls of a set-up, each without its unchanging tail."""
    return [call[1:call.index("--non-interactive")] for call in calls if "--non-interactive" in call]


class SettingUp(support.CloudTestCase):
    def test_onedrive_question_by_question(self):
        signin.set_up(tools.Tools(), "onedrive", "onedrive")
        self.assertEqual(steps(self.calls("rclone")), [
            ["config", "create", "onedrive", "onedrive"],
            ["config", "update", "onedrive", "--continue", "--state", "*oauth-islocal,choose_type,,", "--result", "true"],
            ["config", "update", "onedrive", "--continue", "--state", "choose_type_done", "--result", "onedrive"],
            ["config", "update", "onedrive", "--continue", "--state", "driveid_final", "--result", "id-personal"],
            ["config", "update", "onedrive", "--continue", "--state", "driveid_final_end", "--result", "true"],
        ])
        for call in self.calls("rclone"):
            # Always this program's own file, never the person's rclone.conf.
            self.assertEqual(call[-2:], ["--config", str(self.conf)])
        self.assertIn("drive_id = id-personal", self.conf.read_text())

    def test_dropbox_needs_only_the_browser(self):
        signin.set_up(tools.Tools(), "dropbox", "dropbox")
        self.assertEqual(steps(self.calls("rclone")), [
            ["config", "create", "dropbox", "dropbox"],
            ["config", "update", "dropbox", "--continue", "--state", "*oauth-islocal,,,", "--result", "true"],
        ])

    def test_options_are_given_again_with_every_answer(self):
        # rclone's rule for --continue; the stand-in drive is set up so.
        signin.set_up(tools.Tools(), "try", "alias", ("remote", "/srv/files"))
        self.assertEqual(steps(self.calls("rclone")), [["config", "create", "try", "alias", "remote", "/srv/files"]])
        self.assertIn("remote = /srv/files", self.conf.read_text())

    def test_the_file_with_the_token_is_for_the_person_only(self):
        signin.set_up(tools.Tools(), "dropbox", "dropbox")
        self.assertIn(support.TOKEN, self.conf.read_text())
        # The stand-in, like rclone, writes a new file; it comes out wider
        # than it should (0644) and has to be narrowed again.
        self.assertEqual(support.mode(self.conf), 0o600)
        self.assertEqual(support.mode(self.conf.parent), 0o700)

    def test_the_folder_is_narrowed_even_if_it_was_there(self):
        self.conf.parent.mkdir(parents=True)
        os.chmod(self.conf.parent, 0o755)
        self.conf.write_text("")
        os.chmod(self.conf, 0o644)
        signin.set_up(tools.Tools(), "dropbox", "dropbox")
        self.assertEqual((support.mode(self.conf.parent), support.mode(self.conf)), (0o700, 0o600))

    def test_signing_in_again_replaces_the_token(self):
        signin.set_up(tools.Tools(), "dropbox", "dropbox")
        self.forget_calls()
        signin.set_up(tools.Tools(), "dropbox")
        self.assertEqual(steps(self.calls("rclone")), [
            ["config", "update", "dropbox"],
            ["config", "update", "dropbox", "--continue", "--state", "*oauth-confirm,,,", "--result", "true"],
            ["config", "update", "dropbox", "--continue", "--state", "*oauth-islocal,,,", "--result", "true"],
        ])


class SeveralDrives(support.CloudTestCase):
    DRIVES = [["id-library", "Documents (documentLibrary)"], ["id-own", "OneDrive (business)"], ["id-other", "Archive (documentLibrary)"]]

    def test_the_person_is_asked_with_their_own_drive_offered_first(self):
        self.behave(drives=self.DRIVES)
        asked = []

        def pick(choices, preferred):
            asked.append((choices, preferred))
            return "id-other"

        signin.set_up(tools.Tools(), "onedrive", "onedrive", pick_drive=pick)
        self.assertEqual(asked, [([tuple(drive) for drive in self.DRIVES], "id-own")])
        self.assertIn("drive_id = id-other", self.conf.read_text())

    def test_with_nobody_to_ask_their_own_drive_is_taken(self):
        self.behave(drives=self.DRIVES)
        signin.set_up(tools.Tools(), "onedrive", "onedrive")
        self.assertIn("drive_id = id-own", self.conf.read_text())

    def test_closing_the_question_stops_the_set_up(self):
        self.behave(drives=self.DRIVES)
        with self.assertRaises(tools.Stopped):
            signin.set_up(tools.Tools(), "onedrive", "onedrive", pick_drive=lambda choices, preferred: None)

    def test_one_drive_is_not_asked_about(self):
        signin.set_up(tools.Tools(), "onedrive", "onedrive", pick_drive=lambda *_: self.fail("asked"))

    def test_an_account_without_a_drive(self):
        self.behave(drives=[])
        with self.assertRaises(signin.Failed) as failed:
            signin.set_up(tools.Tools(), "onedrive", "onedrive")
        self.assertEqual(failed.exception.problem, words.NO_DRIVE)

    def test_which_drive_is_offered_first(self):
        self.assertEqual(signin.preferred([("a", "Shared (documentLibrary)"), ("b", "OneDrive (personal)")]), "b")
        self.assertEqual(signin.preferred([("a", "X (documentLibrary)"), ("b", "Y (documentLibrary)")]), "a")


class GoingWrong(support.CloudTestCase):
    def test_what_went_wrong_in_the_browser_step(self):
        for how, problem in (("busy", words.WAITING), ("no_network", words.NO_NETWORK), ("denied", words.REFUSED)):
            with self.subTest(how=how):
                self.behave(sign_in=how)
                with self.assertRaises(signin.Failed) as failed:
                    signin.set_up(tools.Tools(), "onedrive", "onedrive")
                self.assertEqual(failed.exception.problem, problem)
                self.assertEqual(support.mode(self.conf), 0o600)

    def test_rclone_is_not_installed(self):
        (self.bin / "rclone").unlink()
        with support.mock.patch.dict(os.environ, {"PATH": str(self.bin)}):
            with self.assertRaises(signin.Failed) as failed:
                signin.set_up(tools.Tools(), "onedrive", "onedrive")
            self.assertIsNone(signin.known(tools.Tools()))
        self.assertEqual(failed.exception.problem, words.MISSING)

    def test_the_waiting_can_be_stopped(self):
        self.behave(sign_in="hang")
        started = time.monotonic()
        held = []

        @contextlib.contextmanager
        def browser():
            held.append("open")
            try:
                yield lambda: time.monotonic() - started > 0.6
            finally:
                held.append("closed")

        with self.assertRaises(tools.Stopped):
            signin.set_up(tools.Tools(), "onedrive", "onedrive", browser=browser)
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual(held, ["open", "closed"])
        self.assertEqual(support.mode(self.conf), 0o600)

    def test_a_sign_in_nobody_finishes_ends_by_itself(self):
        self.behave(sign_in="hang")
        with support.mock.patch.object(signin, "SIGN_IN_LIMIT", 0.5):
            with self.assertRaises(tools.Stopped):
                signin.set_up(tools.Tools(), "dropbox", "dropbox")

    def test_a_question_that_wants_a_secret_is_never_answered(self):
        self.behave(first_question="secret")
        with self.assertRaises(signin.Failed):
            signin.set_up(tools.Tools(), "onedrive", "onedrive")
        self.assertEqual(len(self.calls("rclone")), 1)
        with self.assertRaises(signin.Failed):
            signin.answer_for({"Name": "config_token", "Sensitive": True, "DefaultStr": ""}, None)

    def test_other_questions_get_rclones_own_answer(self):
        self.assertEqual(signin.answer_for({"Name": "config_change_team_drive", "Default": False, "DefaultStr": "false"}, None), "false")
        self.assertEqual(signin.answer_for({"Name": "config_x", "Default": True}, None), "true")
        self.assertEqual(signin.answer_for({"Name": "config_x", "Default": 5}, None), "5")
        self.assertEqual(signin.answer_for({"Name": "config_x"}, None), "")
        with self.assertRaises(signin.Failed):
            signin.answer_for({"Name": "config_site", "Required": True, "DefaultStr": ""}, None)

    def test_an_answer_that_is_not_a_question(self):
        for printed in ("", "no json here", "{broken"):
            with self.subTest(printed=printed):
                with self.assertRaises(signin.Failed):
                    signin.question(printed)
        self.assertEqual(signin.question('NOTICE: x\n{"State": "", "Option": null, "Error": ""}'), ("", {}, ""))


class Forgetting(support.CloudTestCase):
    def test_forgetting_takes_the_token_out(self):
        signin.set_up(tools.Tools(), "dropbox", "dropbox")
        signin.set_up(tools.Tools(), "onedrive", "onedrive")
        self.assertEqual(signin.known(tools.Tools()), ["dropbox", "onedrive"])
        self.assertTrue(signin.forget(tools.Tools(), "dropbox"))
        self.assertEqual(signin.known(tools.Tools()), ["onedrive"])
        self.assertNotIn("[dropbox]", self.conf.read_text())
        self.assertEqual(support.mode(self.conf), 0o600)

    def test_no_file_means_no_drives_and_no_call(self):
        self.assertEqual(signin.known(tools.Tools()), [])
        self.assertEqual(self.calls("rclone"), [])


class DryRun(support.CloudTestCase):
    def test_the_commands_are_printed_and_none_is_run(self):
        out = io.StringIO()
        signin.set_up(tools.Tools(dry_run=True, out=out), "onedrive", "onedrive")
        signin.forget(tools.Tools(dry_run=True, out=out), "onedrive")
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0], f"rclone config create onedrive onedrive --non-interactive --config {where.rclone_conf()}")
        self.assertEqual(lines[-1], f"rclone config delete onedrive --config {where.rclone_conf()}")
        self.assertEqual(self.calls(), [])
        self.assertFalse(self.conf.parent.exists())


if __name__ == "__main__":
    support.unittest.main()
