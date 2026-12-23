"""Tests for nozaos_cloud.words: what went wrong, in plain words."""

import support
from nozaos_cloud import words

SAID = {
    words.NO_NETWORK: [
        'CRITICAL: Failed to create file system for "onedrive:": failed to get root: Get "https://graph.microsoft.com/v1.0/drives/x/root": dial tcp: lookup graph.microsoft.com on 127.0.0.53:53: no such host',
        "couldn't fetch token: Post \"https://login.microsoftonline.com/common/oauth2/v2.0/token\": dial tcp: lookup login.microsoftonline.com: Temporary failure in name resolution",
        "ERROR : IO error: connect: network is unreachable",
        "net/http: TLS handshake timeout",
    ],
    words.SIGN_IN: [
        'CRITICAL: Failed to create file system for "onedrive:": failed to get root: couldn\'t fetch token: invalid_grant: maybe token expired? - try refreshing with "rclone config reconnect onedrive:"',
        "ERROR : /: Dir.Stat error: expired_access_token/..",
        "InvalidAuthenticationToken: Access token has expired or is not yet valid.",
    ],
    words.GONE: [
        'CRITICAL: Failed to create file system for "onedrive:": didn\'t find section in config file ("onedrive")',
        "Error: couldn't find type field in config",
    ],
    words.REFUSED: [
        'Error: config failed to refresh token: failed to get token: oauth2: "access_denied" "The user has denied access"',
        "AADSTS90094: Need admin approval",
    ],
    words.WAITING: [
        "Error: config failed to refresh token: failed to start auth webserver: listen tcp 127.0.0.1:53682: bind: address already in use",
    ],
    words.NOT_EMPTY: [
        'CRITICAL: Fatal error: failed to mount FUSE fs: "/home/an/OneDrive" is not empty, use --allow-non-empty to mount anyway',
    ],
    words.MISSING: [
        'CRITICAL: Fatal error: failed to mount FUSE fs: fusermount: exec: "fusermount3": executable file not found in $PATH',
    ],
    words.SLOW: [
        "ERROR : Too many requests. Trying again in 120 seconds.: activityLimitReached",
        "too_many_requests/..: retry after 15s",
    ],
    words.OTHER: ["CRITICAL: Fatal error: something nobody thought of"],
}


class Classifying(support.CloudTestCase):
    def test_what_rclone_says(self):
        for problem, lines in SAID.items():
            for line in lines:
                with self.subTest(line=line[:50]):
                    self.assertEqual(words.classify(line), problem)

    def test_nothing_said_is_no_problem(self):
        self.assertEqual(words.classify(""), "")
        self.assertEqual(words.classify("\n  \n"), "")

    def test_the_units_own_clean_up_is_not_a_fault(self):
        self.assertEqual(words.classify("fusermount3: entry for /home/an/OneDrive not found in /etc/mtab"), "")
        self.assertEqual(words.latest(["fusermount3: entry for /home/an/OneDrive not found in /etc/mtab"]), "")

    def test_the_newest_problem_in_a_log_wins(self):
        log = [SAID[words.NO_NETWORK][0], "Starting nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive...",
               SAID[words.SIGN_IN][0], "nozaos-cloud@onedrive.service: Scheduled restart job, restart counter is at 4."]
        self.assertEqual(words.latest(log), words.SIGN_IN)
        self.assertEqual(words.latest(reversed(log)), words.NO_NETWORK)

    def test_a_fault_from_before_the_drive_last_worked_is_over(self):
        # The lines of a real unit, as journalctl --output cat gives them.
        earlier = ["Starting nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive...",
                   'ERROR+4: Failed to create file system for "onedrive:": dial tcp: lookup graph.microsoft.com: no such host',
                   "nozaos-cloud@onedrive.service: Main process exited, code=exited, status=1/FAILURE",
                   "nozaos-cloud@onedrive.service: Failed with result 'exit-code'.",
                   "Failed to start nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive."]
        self.assertEqual(words.latest(earlier), words.NO_NETWORK)
        worked = earlier + ["Starting nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive...",
                            "Started nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive."]
        self.assertEqual(words.latest(worked), "")
        self.assertEqual(words.latest(worked + ["Starting nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive..."]), "")
        self.assertEqual(words.latest(worked + [SAID[words.SIGN_IN][0]]), words.SIGN_IN)
        self.assertEqual(words.latest(earlier + ["Stopped nozaos-cloud@onedrive.service - NozaOS cloud drive onedrive."]), "")

    def test_a_log_without_a_fault(self):
        self.assertEqual(words.latest(["Starting NozaOS cloud drive onedrive...", "Started NozaOS cloud drive onedrive."]), "")
        self.assertEqual(words.latest([]), "")

    def test_a_fault_nobody_knows_is_still_a_fault(self):
        self.assertEqual(words.latest(["Starting…", "CRITICAL: Fatal error: something nobody thought of"]), words.OTHER)


class Saying(support.CloudTestCase):
    def test_every_problem_has_a_sentence_without_jargon(self):
        for problem in list(SAID) + [words.NO_DRIVE, "something else"]:
            text = words.text(problem, "OneDrive", "/home/an/OneDrive", "Microsoft")
            with self.subTest(problem=problem):
                self.assertTrue(text.endswith("."))
                for jargon in ("token", "mount", "FUSE", "OAuth", "systemd", "{", "}"):
                    self.assertNotIn(jargon, text)

    def test_the_sentences_people_are_told(self):
        self.assertIn("no connection to the internet", words.text(words.NO_NETWORK))
        self.assertIn("Connect again", words.text(words.SIGN_IN))
        self.assertIn("/home/an/OneDrive", words.text(words.NOT_EMPTY, "OneDrive", "/home/an/OneDrive"))
        self.assertIn("Microsoft", words.text(words.SLOW, "OneDrive", "", "Microsoft"))


if __name__ == "__main__":
    support.unittest.main()
