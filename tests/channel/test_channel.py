"""nozaos-channel: which versions a PC follows, against a stand-in for the
update service."""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "system_files/usr/libexec/nozaos-channel"

FAKE = """#!/usr/bin/bash
if [[ "$1" == status ]]; then cat "$FAKE_STATUS"; exit 0; fi
echo "$@" >> "$FAKE_LOG"
exit "${FAKE_EXIT:-0}"
"""


class Channel(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        work = Path(self.dir.name)
        self.fake = work / "rpm-ostree"
        self.fake.write_text(FAKE)
        self.fake.chmod(self.fake.stat().st_mode | stat.S_IXUSR)
        self.status = work / "status.json"
        self.log = work / "log"

    def run_tool(self, reference, *arguments, exit_code=0):
        deployments = [{"booted": False, "container-image-reference": "ostree-image-signed:docker://example.org/other:old"}]
        if reference is not None:
            deployments.append({"booted": True, "container-image-reference": reference})
        else:
            deployments.append({"booted": True})
        self.status.write_text(json.dumps({"deployments": deployments}))
        environment = dict(os.environ, NOZAOS_RPM_OSTREE=str(self.fake), FAKE_STATUS=str(self.status),
                           FAKE_LOG=str(self.log), FAKE_EXIT=str(exit_code))
        return subprocess.run([str(TOOL), *arguments], capture_output=True, text=True, env=environment)

    def asked(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_every_build_is_the_testing_channel(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/hungnv26/nozaos:latest", "show")
        self.assertEqual(done.stdout.strip(), "testing ostree-image-signed:docker://ghcr.io/hungnv26/nozaos:latest")

    def test_the_nvidia_version_has_the_same_two_channels(self):
        self.assertTrue(self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia", "show").stdout.startswith("testing "))
        self.assertTrue(self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia-stable", "show").stdout.startswith("stable "))

    def test_another_name_is_reported_as_other(self):
        self.assertTrue(self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:pr-12", "show").stdout.startswith("other "))

    def test_moving_to_stable_asks_for_the_stable_name_of_the_same_image(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/hungnv26/nozaos:latest", "set", "stable")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.asked(), ["rebase ostree-image-signed:docker://ghcr.io/hungnv26/nozaos:stable"])

    def test_the_nvidia_version_stays_the_nvidia_version(self):
        self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia", "set", "stable")
        self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia-stable", "set", "testing")
        self.assertEqual(self.asked(), ["rebase ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia-stable",
                                        "rebase ostree-image-signed:docker://ghcr.io/x/nozaos:nvidia"])

    def test_the_way_the_image_is_checked_is_kept(self):
        self.run_tool("ostree-unverified-registry:ghcr.io/x/nozaos:stable", "set", "testing")
        self.assertEqual(self.asked(), ["rebase ostree-unverified-registry:ghcr.io/x/nozaos:latest"])

    def test_nothing_is_asked_when_already_there(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:stable", "set", "stable")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.asked(), [])

    def test_a_pc_on_another_name_is_left_alone(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:pr-12", "set", "stable")
        self.assertEqual(done.returncode, 4)
        self.assertEqual(self.asked(), [])

    def test_a_failed_change_is_reported(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:latest", "set", "stable", exit_code=1)
        self.assertEqual(done.returncode, 1)

    def test_a_system_that_follows_no_image_says_so(self):
        done = self.run_tool(None, "show")
        self.assertEqual(done.returncode, 3)

    def test_only_the_two_channels_can_be_asked_for(self):
        done = self.run_tool("ostree-image-signed:docker://ghcr.io/x/nozaos:latest", "set", "nightly")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(self.asked(), [])


if __name__ == "__main__":
    unittest.main()
