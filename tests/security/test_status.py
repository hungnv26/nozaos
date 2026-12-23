"""Tests for /usr/libexec/nozaos-security-status, the script behind the
Security page of Settings. Plain unittest; nothing on the machine that runs
them is looked at: every answer is worked out from text in samples/ or in
the test itself.

Run them from the top of the repo:

    python3 -m unittest discover -s tests/security -v

Captured on the Lenovo X280 test PC on 2026-12-23 (firewall on, Secure Boot
off, disk not encrypted, an update waiting for a restart): firewall-on.txt,
update-check.txt, disks-plain.json, secure-boot-off.txt and
deployments-restart.json (shortened: the real one is 170 KB). Written by
hand after the shape of those: disks-encrypted.json and the texts below.
"""

import importlib.machinery
import importlib.util
import io
import json
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPT = REPO / "system_files/usr/libexec/nozaos-security-status"

# The script has no ".py" at the end of its name, so it is loaded by path.
# Python must not leave a __pycache__ folder beside it: that folder would
# end up in the image.
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("nozaos_security_status", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
status = importlib.util.module_from_spec(spec)
loader.exec_module(status)


def sample(name):
    return (HERE / "samples" / name).read_text(encoding="utf-8")


# The moment the samples were captured, near enough: 23 December 2026.
NOW = 1798000000


class StandIn:
    """A PC that answers from samples instead of running commands."""

    def __init__(self, outputs, has_efi=True, variable=None):
        self.outputs = outputs
        self.efi = has_efi
        self.variable = variable
        self.asked = []

    def run(self, name):
        self.asked.append(name)
        return self.outputs.get(name)

    def has_efi(self):
        return self.efi

    def secure_boot_variable(self):
        return self.variable


def deployments(*versions, cached=None):
    return json.dumps({"deployments": list(versions), "transaction": None, "cached-update": cached})


RUNNING = {"booted": True, "staged": False, "checksum": "aaa", "version": "latest.20261222-96dfc66"}
OLDER = {"booted": False, "staged": False, "checksum": "000", "version": "latest.20261220-1111111"}
STAGED = {"booted": False, "staged": True, "checksum": "bbb", "version": "latest.20261223-2222222"}


def check(last="@1797981151", timer="active", result="success"):
    return (
        f"Id=rpm-ostreed-automatic.timer\nActiveState={timer}\nLastTriggerUSec={last}\nResult=success\n"
        f"\nId=rpm-ostreed-automatic.service\nActiveState=inactive\nResult={result}\n"
    )


class Firewall(unittest.TestCase):
    def test_running_and_starting_with_the_pc(self):
        self.assertEqual(status.firewall(sample("firewall-on.txt")), {"state": "on", "starts_with_pc": True})

    def test_switched_off(self):
        text = "LoadState=loaded\nActiveState=inactive\nUnitFileState=disabled\n"
        self.assertEqual(status.firewall(text), {"state": "off", "starts_with_pc": False})

    def test_stopped_for_now_only(self):
        text = "LoadState=loaded\nActiveState=inactive\nUnitFileState=enabled\n"
        self.assertEqual(status.firewall(text), {"state": "off", "starts_with_pc": True})

    def test_running_for_now_only(self):
        text = "LoadState=loaded\nActiveState=active\nUnitFileState=disabled\n"
        self.assertEqual(status.firewall(text), {"state": "on", "starts_with_pc": False})

    def test_crashed_is_off(self):
        text = "LoadState=loaded\nActiveState=failed\nUnitFileState=enabled\n"
        self.assertEqual(status.firewall(text)["state"], "off")

    def test_masked_does_not_start_with_the_pc(self):
        text = "LoadState=masked\nActiveState=inactive\nUnitFileState=masked\n"
        self.assertEqual(status.firewall(text), {"state": "off", "starts_with_pc": False})

    def test_not_installed(self):
        text = "LoadState=not-found\nActiveState=inactive\nUnitFileState=\n"
        self.assertEqual(status.firewall(text), {"state": "missing", "starts_with_pc": None})

    def test_no_answer(self):
        for text in (None, "", "Failed to connect to bus: No such file or directory\n"):
            self.assertEqual(status.firewall(text), {"state": "unknown", "starts_with_pc": None})


class Updates(unittest.TestCase):
    def test_the_test_pc_has_an_update_waiting_for_a_restart(self):
        answer = status.updates(sample("deployments-restart.json"), sample("update-check.txt"), NOW)
        self.assertEqual(answer, {"state": "restart", "last_check": 1797981151, "automatic": True})

    def test_up_to_date(self):
        answer = status.updates(deployments(RUNNING, OLDER), check(), NOW)
        self.assertEqual(answer, {"state": "up_to_date", "last_check": 1797981151, "automatic": True})

    def test_an_older_version_kept_for_going_back_is_not_an_update(self):
        self.assertEqual(status.updates(deployments(RUNNING, OLDER), check(), NOW)["state"], "up_to_date")

    def test_staged(self):
        self.assertEqual(status.updates(deployments(STAGED, RUNNING), check(), NOW)["state"], "restart")

    def test_going_back_also_waits_for_a_restart(self):
        # "rpm-ostree rollback" puts the older version first without "staged".
        self.assertEqual(status.updates(deployments(OLDER, RUNNING), check(), NOW)["state"], "restart")

    def test_found_but_not_downloaded(self):
        cached = {"ref-has-new-commit": True, "checksum": "bbb"}
        self.assertEqual(status.updates(deployments(RUNNING, cached=cached), check(), NOW)["state"], "available")

    def test_what_was_found_is_the_version_in_use(self):
        # After the restart into an update, the note about it is still there.
        cached = {"ref-has-new-commit": True, "checksum": "aaa"}
        self.assertEqual(status.updates(deployments(RUNNING, cached=cached), check(), NOW)["state"], "up_to_date")

    def test_not_looked_for_a_week(self):
        long_ago = NOW - 8 * 24 * 3600
        answer = status.updates(deployments(RUNNING), check(last=f"@{long_ago}"), NOW)
        self.assertEqual(answer, {"state": "not_checked", "last_check": long_ago, "automatic": True})

    def test_never_looked(self):
        for never in ("", "@0", "n/a"):
            answer = status.updates(deployments(RUNNING), check(last=never), NOW)
            self.assertEqual(answer, {"state": "not_checked", "last_check": None, "automatic": True})

    def test_a_look_that_failed_does_not_count(self):
        answer = status.updates(deployments(RUNNING), check(result="exit-code"), NOW)
        self.assertEqual(answer, {"state": "not_checked", "last_check": None, "automatic": True})

    def test_an_update_waiting_shows_even_when_the_last_look_failed(self):
        answer = status.updates(deployments(STAGED, RUNNING), check(result="exit-code"), NOW)
        self.assertEqual(answer["state"], "restart")

    def test_automatic_updates_switched_off(self):
        answer = status.updates(deployments(RUNNING), check(timer="inactive"), NOW)
        self.assertIs(answer["automatic"], False)

    def test_no_answer_about_the_daily_look(self):
        answer = status.updates(deployments(RUNNING), None, NOW)
        self.assertEqual(answer, {"state": "not_checked", "last_check": None, "automatic": None})

    def test_no_answer_about_versions(self):
        for text in (None, "", "error: Failed to connect\n", "{}", '{"deployments": []}', '{"deployments": [{"booted": false}]}'):
            answer = status.updates(text, check(), NOW)
            self.assertEqual(answer, {"state": "unknown", "last_check": 1797981151, "automatic": True})


class Encryption(unittest.TestCase):
    def test_the_test_pc_is_not_encrypted(self):
        self.assertEqual(status.encryption(sample("disks-plain.json")), {"state": "off", "device": "nvme0n1p2"})

    def test_encrypted(self):
        answer = status.encryption(sample("disks-encrypted.json"))
        self.assertEqual(answer["state"], "on")
        self.assertTrue(answer["device"].startswith("luks-"))

    def test_volumes_on_an_encrypted_partition(self):
        text = json.dumps({"blockdevices": [{"name": "sda", "type": "disk", "mountpoints": [None], "children": [
            {"name": "sda2", "type": "part", "mountpoints": [None], "children": [
                {"name": "luks-1", "type": "crypt", "mountpoints": [None], "children": [
                    {"name": "fedora-root", "type": "lvm", "mountpoints": ["/sysroot", "/etc", "/var"]},
                ]},
            ]},
        ]}]})
        self.assertEqual(status.encryption(text), {"state": "on", "device": "fedora-root"})

    def test_only_another_disk_is_encrypted(self):
        text = json.dumps({"blockdevices": [
            {"name": "sda", "type": "disk", "mountpoints": [None], "children": [
                {"name": "sda1", "type": "part", "mountpoints": ["/sysroot", "/etc", "/var"]},
            ]},
            {"name": "sdb", "type": "disk", "mountpoints": [None], "children": [
                {"name": "luks-2", "type": "crypt", "mountpoints": ["/run/media/me/Backup"]},
            ]},
        ]})
        self.assertEqual(status.encryption(text), {"state": "off", "device": "sda1"})

    def test_an_ordinary_root_without_sysroot(self):
        text = json.dumps({"blockdevices": [{"name": "vda", "type": "disk", "mountpoints": [None], "children": [
            {"name": "vda1", "type": "part", "mountpoints": ["/"]},
        ]}]})
        self.assertEqual(status.encryption(text), {"state": "off", "device": "vda1"})

    def test_older_lsblk_with_one_place_per_device(self):
        text = json.dumps({"blockdevices": [{"name": "sda", "type": "disk", "mountpoint": None, "children": [
            {"name": "luks-3", "type": "crypt", "mountpoint": "/sysroot"},
        ]}]})
        self.assertEqual(status.encryption(text), {"state": "on", "device": "luks-3"})

    def test_system_disk_not_in_the_list(self):
        text = json.dumps({"blockdevices": [{"name": "zram0", "type": "disk", "mountpoints": ["[SWAP]"]}]})
        self.assertEqual(status.encryption(text), {"state": "unknown", "device": None})

    def test_no_answer(self):
        for text in (None, "", "lsblk: unknown column: MOUNTPOINTS\n", "{}", '{"blockdevices": null}'):
            self.assertEqual(status.encryption(text), {"state": "unknown", "device": None})


class SecureBoot(unittest.TestCase):
    ON = bytes([6, 0, 0, 0, 1])
    OFF = bytes([6, 0, 0, 0, 0])

    def test_the_test_pc_has_it_off(self):
        self.assertEqual(status.secure_boot(sample("secure-boot-off.txt"), True, self.OFF), {"state": "off"})

    def test_on(self):
        self.assertEqual(status.secure_boot("SecureBoot enabled\n", True, self.ON), {"state": "on"})

    def test_on_in_the_firmware_but_not_checked(self):
        text = "SecureBoot enabled\nSecureBoot validation is disabled in shim\n"
        self.assertEqual(status.secure_boot(text, True, self.ON), {"state": "off"})

    def test_off_in_setup_mode(self):
        text = "SecureBoot disabled\nPlatform is in Setup Mode\n"
        self.assertEqual(status.secure_boot(text, True, self.OFF), {"state": "off"})

    def test_pc_without_it(self):
        for text in ("This system doesn't support Secure Boot\n", "EFI variables are not supported on this system\n"):
            self.assertEqual(status.secure_boot(text, False, None), {"state": "unsupported"})

    def test_without_mokutil_the_firmware_is_asked(self):
        self.assertEqual(status.secure_boot(None, True, self.ON), {"state": "on"})
        self.assertEqual(status.secure_boot(None, True, self.OFF), {"state": "off"})

    def test_an_answer_that_says_nothing_falls_back_on_the_firmware(self):
        self.assertEqual(status.secure_boot("Failed to read SecureBoot\n", True, self.ON), {"state": "on"})

    def test_without_mokutil_on_an_old_style_pc(self):
        self.assertEqual(status.secure_boot(None, False, None), {"state": "unsupported"})

    def test_firmware_setting_missing_or_cut_short(self):
        self.assertEqual(status.secure_boot(None, True, None), {"state": "unknown"})
        self.assertEqual(status.secure_boot(None, True, b"\x06\x00"), {"state": "unknown"})


class Whole(unittest.TestCase):
    def pc(self):
        return StandIn(
            {
                "firewall": sample("firewall-on.txt"),
                "deployments": sample("deployments-restart.json"),
                "update_check": sample("update-check.txt"),
                "disks": sample("disks-plain.json"),
                "secure_boot": sample("secure-boot-off.txt"),
            },
            variable=SecureBoot.OFF,
        )

    def test_the_test_pc(self):
        pc = self.pc()
        self.assertEqual(
            status.collect(pc, NOW),
            {
                "firewall": {"state": "on", "starts_with_pc": True},
                "updates": {"state": "restart", "last_check": 1797981151, "automatic": True},
                "encryption": {"state": "off", "device": "nvme0n1p2"},
                "secure_boot": {"state": "off"},
            },
        )
        self.assertEqual(sorted(pc.asked), sorted(status.COMMANDS))

    def test_a_pc_that_answers_nothing(self):
        self.assertEqual(
            status.collect(StandIn({}, has_efi=False), NOW),
            {
                "firewall": {"state": "unknown", "starts_with_pc": None},
                "updates": {"state": "unknown", "last_check": None, "automatic": None},
                "encryption": {"state": "unknown", "device": None},
                "secure_boot": {"state": "unsupported"},
            },
        )

    def test_prints_one_json_object(self):
        out = io.StringIO()
        self.assertEqual(status.main([], self.pc(), out), 0)
        printed = json.loads(out.getvalue())
        self.assertEqual(sorted(printed), ["encryption", "firewall", "secure_boot", "updates"])
        self.assertEqual(out.getvalue().count("\n"), 1)

    def test_prints_one_value(self):
        for path, expected in (
            ("firewall.state", "on\n"),
            ("firewall.starts_with_pc", "true\n"),
            ("updates.last_check", "1797981151\n"),
            ("encryption.device", "nvme0n1p2\n"),
            ("secure_boot", '{"state": "off"}\n'),
        ):
            out = io.StringIO()
            self.assertEqual(status.main([path], self.pc(), out), 0)
            self.assertEqual(out.getvalue(), expected)

    def test_refuses_what_it_does_not_know(self):
        for arguments in (["firewall.colour"], ["nothing"], ["--help"], ["firewall.state", "extra"]):
            out = io.StringIO()
            err = io.StringIO()
            self.assertEqual(status.main(arguments, self.pc(), out, err), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotEqual(err.getvalue(), "")

    def test_commands_are_fixed_lists_that_only_read(self):
        for name, command in status.COMMANDS.items():
            self.assertIsInstance(command, list, name)
            self.assertNotIn("pkexec", command)
            self.assertNotIn("sudo", command)

    def test_a_command_that_is_not_installed_gives_no_answer(self):
        real = status.System()
        status.COMMANDS["nothing"] = ["/nonexistent/nozaos-no-such-command"]
        try:
            self.assertIsNone(real.run("nothing"))
        finally:
            del status.COMMANDS["nothing"]


if __name__ == "__main__":
    unittest.main()
