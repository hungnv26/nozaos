"""Tests for nozaos_report.collect: what is read from a PC, and what never is.

The PC is made up (support.FakeSystem), so these need no real system.
"""

import types
import unittest
from unittest import mock

import support
from nozaos_report import collect


class WhatIsRead(support.ReportTestCase):
    def setUp(self):
        super().setUp()
        self.system = support.FakeSystem()
        self.facts, self.identity = collect.collect("the screen stays black", self.system)

    def test_the_facts(self):
        facts = self.facts
        self.assertEqual(facts["description"], "the screen stays black")
        self.assertEqual(facts["version"], {
            "name": "NozaOS 0.1", "version": "0.1", "detail": "0.1 (built on Fedora 45)",
            "image": "nozaos:latest", "built": "2026-12-23T04:26:40Z", "variant": "standard"})
        self.assertEqual(facts["model"], "LENOVO 20KFS0PL00 (ThinkPad X280)")
        self.assertEqual(facts["processor"], "Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz")
        self.assertEqual(facts["memory"], "8 GB")
        self.assertEqual(facts["graphics"], ["i915"])
        self.assertEqual(facts["language"], "vi_VN.UTF-8")
        self.assertEqual(len(facts["checkups"]), 2)
        self.assertEqual(facts["failed"]["session"], ["app-firefox@3f2a.service"])
        self.assertEqual(facts["failed"]["system"], ["run-media-an-USB\\x20AN.mount"])
        self.assertEqual(len(facts["journal"]["session"]), 11)
        self.assertEqual(len(facts["journal"]["system"]), 11)

    def test_who_and_where_for_taking_out(self):
        who = self.identity
        self.assertEqual((who.user, who.real_name, who.host), (support.USER, support.REAL_NAME, support.HOST))
        self.assertEqual(set(who.homes), {"/var/home/an", "/home/an"})
        for name in support.NETWORKS + support.NEIGHBOURS:
            self.assertIn(name, who.networks)

    def test_what_identifies_the_pc_is_never_read(self):
        read = " ".join(self.system.read_paths)
        for never in ("machine-id", "serial", "uuid", "board_", "chassis", "/home", "nozaos-cloud", "rclone"):
            self.assertNotIn(never, read)
        self.assertEqual(sorted(set(self.system.read_paths)), [
            "/etc/os-release", "/proc/cpuinfo", "/proc/meminfo", "/sys/class/dmi/id/product_name",
            "/sys/class/dmi/id/product_version", "/sys/class/dmi/id/sys_vendor", "/usr/share/nozaos/variant"])

    def test_only_these_commands_are_run(self):
        programs = sorted({command[0] for command in self.system.ran})
        self.assertEqual(programs, ["bootc", "journalctl", "nmcli", "rpm-ostree", "systemctl"])
        ran = " ".join(" ".join(command) for command in self.system.ran)
        for never in ("lsblk", "blkid", "dmidecode", "hostnamectl", "ip ", "ping", "curl", "find", "ls "):
            self.assertNotIn(never, ran)
        # The journal: this start-up only, warnings and worse, no PC name
        # on the lines, 200 lines at most.
        journals = [command for command in self.system.ran if command[0] == "journalctl"]
        self.assertEqual(len(journals), 2)
        for command in journals:
            for word in ("-b", "-p", "4", "--no-hostname", "-n", "200"):
                self.assertIn(word, command)
        # Wi-Fi names come from the list the PC already has: no new scan.
        scans = [command for command in self.system.ran if command[:1] == ["nmcli"] and "wifi" in command]
        self.assertEqual([command[-2:] for command in scans], [["--rescan", "no"]])

    def test_nothing_touches_the_network(self):
        with support.network() as seen:
            collect.collect("x", support.FakeSystem())
        self.assertNoConnection(seen)
        self.assertEqual(seen.commands(), [])


class Versions(unittest.TestCase):
    def test_bootc_when_it_answers(self):
        system = support.FakeSystem()
        system.commands["bootc", "status"] = (
            '{"status": {"booted": {"image": {"image": {"image": "ghcr.io/someone/nozaos-nvidia:testing"},'
            ' "version": "45.20261223.0", "timestamp": "2026-12-23T04:11:22.123Z",'
            ' "imageDigest": "sha256:0f1e2d3c"}}}}')
        about = collect.version(system)
        self.assertEqual((about["image"], about["built"], about["variant"]),
                         ("nozaos-nvidia:testing", "2026-12-23T04:11:22Z", "nvidia"))
        self.assertNotIn(["rpm-ostree", "status", "--json"], system.ran)

    def test_the_variant_file_wins(self):
        system = support.FakeSystem()
        system.files["/usr/share/nozaos/variant"] = "nvidia\n"
        self.assertEqual(collect.version(system)["variant"], "nvidia")

    def test_os_release_alone(self):
        system = support.FakeSystem()
        system.commands["rpm-ostree", "status"] = ""
        about = collect.version(system)
        self.assertEqual((about["version"], about["image"], about["built"], about["variant"]), ("0.1", "", "", "standard"))

    def test_damaged_answers(self):
        for answer in ("not json", "[]", '{"deployments": "x"}', '{"deployments": [7]}', '{"status": 3}'):
            with self.subTest(answer=answer):
                system = support.FakeSystem()
                system.commands["bootc", "status"] = answer
                system.commands["rpm-ostree", "status"] = answer
                self.assertEqual(collect.version(system)["built"], "")

    def test_a_model_nobody_filled_in(self):
        system = support.FakeSystem()
        system.files.update({"/sys/class/dmi/id/sys_vendor": "To Be Filled By O.E.M.\n",
                             "/sys/class/dmi/id/product_name": "B550M\n",
                             "/sys/class/dmi/id/product_version": "Default string\n"})
        self.assertEqual(collect.model(system), "B550M")

    def test_small_readers(self):
        self.assertEqual(collect.image_name("ostree-image-signed:docker://ghcr.io/someone/nozaos:latest"), "nozaos:latest")
        self.assertEqual(collect.image_name(""), "")
        self.assertEqual(collect.iso_time("yesterday"), "")
        self.assertEqual(collect.iso_time(None), "")
        self.assertEqual(collect.nmcli_names("Quán\\: Cà phê\n\nlo\n"), ["Quán: Cà phê", "lo"])
        self.assertEqual(collect.failed_units(support.FakeSystem(), "--system"), ["run-media-an-USB\\x20AN.mount"])

    def test_the_journal_is_cut_to_200_lines(self):
        system = support.FakeSystem()
        system.commands["journalctl", "--user"] = "-- No entries --\n" + "\n".join(f"line {n}" for n in range(500))
        lines = collect.journal(system, "--user")
        self.assertEqual((len(lines), lines[0], lines[-1]), (200, "line 300", "line 499"))

    def test_lines_of_the_cloud_drive_program_are_left_out(self):
        # rclone names the file it could not fetch; that is the person's.
        system = support.FakeSystem()
        system.commands["journalctl", "--user"] = "\n".join([
            "Dec 23 19:53:20 rclone[140931]: ERROR : Tax 2026/salary An.xlsx: Failed to copy: quota",
            "Dec 23 19:53:20 systemd[13217]: nozaos-cloud@onedrive.service: Main process exited, code=exited",
            "Dec 23 19:53:21 kwin_wayland[900]: a warning that stays",
        ])
        self.assertEqual(collect.journal(system, "--user"), ["Dec 23 19:53:21 kwin_wayland[900]: a warning that stays"])



def made_up_checkups(calls):
    """A stand-in for nozaos_ai.checkups that writes down what the network
    check-up would have probed."""
    module = types.SimpleNamespace()
    module.names_resolve = lambda *a, **k: calls.append("look-up") or True
    module.succeeds = lambda command, timeout=10: calls.append("ping") or True

    def run_checkup(name):
        if name == "wifi":
            module.succeeds(["ping", "-c", "1", "192.168.1.1"])
            module.names_resolve()
            return {"title": "Wi-Fi and network", "findings": [],
                    "facts": {"adapters": [{"network": "Nhà Ngô 5G"}, {"network": ""}]}}
        if name == "disk":
            return {"title": "Disk space", "findings": [],
                    "facts": {"largest_folders_in_home": [{"folder": "Ảnh cưới", "size": "12.0 GB"}]}}
        if name == "crashes":
            raise RuntimeError("broken")
        return {"title": name, "findings": [], "facts": {}}

    module.run_checkup = run_checkup
    module.as_text = lambda result: result["title"]
    return module


class Checkups(support.ReportTestCase):
    def test_the_network_checkup_runs_without_its_probes(self):
        calls = []
        module = made_up_checkups(calls)
        resolve, succeeds = module.names_resolve, module.succeeds
        results = collect.run_checkups(module)
        self.assertEqual(calls, [], "the look-up or the ping was run")
        # Put back as they were, for whoever uses the check-ups next.
        self.assertIs(module.names_resolve, resolve)
        self.assertIs(module.succeeds, succeeds)
        # One broken check-up does not cost the others.
        self.assertEqual([entry["text"] for entry in results], ["slow_pc", "Wi-Fi and network", "Disk space", "updates"])
        self.assertEqual(results[1]["hide"], [("Nhà Ngô 5G", "[network]")])
        self.assertEqual(results[2]["hide"], [("Ảnh cưới", "[folder]")])

    def test_probes_that_cannot_be_switched_off_mean_no_network_checkup(self):
        calls = []
        module = made_up_checkups(calls)
        del module.names_resolve  # the check-ups changed under us
        results = collect.run_checkups(module)
        self.assertNotIn("Wi-Fi and network", [entry["text"] for entry in results])
        self.assertEqual(calls, [])

    def test_the_real_checkups_open_no_connection(self):
        """The assistant's own check-ups, on a PC that says it is on Wi-Fi."""
        try:
            from nozaos_ai import checkups
        except ImportError:
            self.skipTest("the AI core is not on the path")
        answers = {
            ("nmcli", "device"): "wlp59s0:wifi:connected:Nhà Ngô 5G\n",
            ("nmcli", "radio"): "enabled\n",
            ("nmcli", "general"): "full\n",
            ("ip", "route"): "default via 192.168.1.1 dev wlp59s0\n",
        }

        def run(command, timeout=10):
            for (program, word), output in answers.items():
                if command[0] == program and word in command:
                    return output
            return ""

        with mock.patch.object(checkups, "run", run), mock.patch.object(checkups.shutil, "which", lambda name: "/usr/bin/" + name), \
                mock.patch.object(checkups, "busiest_programs", lambda *a, **k: []), \
                mock.patch.object(checkups.shutil, "disk_usage", lambda path: types.SimpleNamespace(total=100 * 1024 ** 3, used=40 * 1024 ** 3, free=60 * 1024 ** 3)):
            with support.network() as seen:
                results = collect.run_checkups(checkups)
            # The same check-up as the assistant runs it does probe, so
            # the lines above would notice if the probes came back.
            probed = []
            with mock.patch.object(checkups, "names_resolve", lambda *a, **k: probed.append("look-up") or True), \
                    mock.patch.object(checkups, "succeeds", lambda *a, **k: probed.append("ping") or True):
                checkups.run_checkup("wifi")
            self.assertEqual(sorted(probed), ["look-up", "ping"])
        self.assertNoConnection(seen)
        self.assertEqual(seen.commands(), [], "a command was started (the ping?)")
        self.assertEqual(len(results), 5)
        wifi = results[1]
        self.assertIn("Nhà Ngô 5G", wifi["text"])
        self.assertEqual(wifi["hide"], [("Nhà Ngô 5G", "[network]")])

    def test_without_the_ai_core_there_are_no_checkups(self):
        with mock.patch.dict("sys.modules", {"nozaos_ai": None}):
            self.assertIsNone(collect.System().checkups())


if __name__ == "__main__":
    unittest.main()
