"""Tests for nozaos_ai.checkups.

The first part runs every check-up for real, on whatever machine the tests
are on, and checks only the shape of what comes back: a build container has
no NetworkManager, no crash list and no rpm-ostree, and the check-ups have to
cope with that.

The rest shows a check-up a known situation (a full disk, Wi-Fi switched off,
an update waiting) and checks what it makes of it. The situation is made of
pretend commands put first on the PATH and, where a check-up reads a file or
asks Python, a patched function.
"""

import collections
import json
import os
import socket
import unittest
from unittest import mock

import support
from nozaos_ai import checkups

LEVELS = ("ok", "note", "problem")
GB = 1024 ** 3


class CheckupTestCase(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        # The Wi-Fi check-up changes the time limit of every new socket in
        # the process (see test_the_time_limit_of_other_sockets_is_left_alone);
        # put it back so that the tests after this one are not affected.
        self.addCleanup(socket.setdefaulttimeout, socket.getdefaulttimeout())

    def assert_documented_shape(self, name, result):
        """What docs/ai-interface.md promises for RunCheckup()."""
        self.assertEqual(result["name"], name)
        self.assertEqual(result["title"], checkups.CHECKUPS[name][0])
        self.assertIsInstance(result["findings"], list)
        self.assertTrue(result["findings"], "a check-up always has something to say")
        for entry in result["findings"]:
            self.assertIn(entry["level"], LEVELS)
            self.assertIsInstance(entry["text"], str)
            self.assertTrue(entry["text"].strip())
            self.assertIsInstance(entry.get("advice", ""), str)
        self.assertIsInstance(result["facts"], dict)
        # The whole result crosses D-Bus as JSON, and the facts go to the model.
        json.dumps(result)
        text = checkups.as_text(result)
        self.assertEqual(text.splitlines()[0], result["title"])
        for entry in result["findings"]:
            self.assertIn(entry["text"], text)

    def levels(self, result):
        return [entry["level"] for entry in result["findings"]]

    def texts(self, result):
        return " | ".join(entry["text"] for entry in result["findings"])

    def no_commands(self):
        """An empty PATH: no nmcli, coredumpctl or rpm-ostree, and no ps, du, ip or systemctl either."""
        empty = self.home / "no-commands"
        empty.mkdir()
        os.environ["PATH"] = str(empty)


class OnThisMachineTest(CheckupTestCase):
    def test_every_checkup_returns_the_documented_shape(self):
        for name in checkups.CHECKUPS:
            with self.subTest(checkup=name):
                self.assert_documented_shape(name, checkups.run_checkup(name))

    def test_every_checkup_copes_with_a_machine_that_has_no_tools_at_all(self):
        self.no_commands()
        for name in checkups.CHECKUPS:
            with self.subTest(checkup=name):
                self.assert_documented_shape(name, checkups.run_checkup(name))

    def test_the_disk_checkup_finds_the_folders_in_home(self):
        if not checkups.run(["du", "-x", "-d", "1", "-B1", str(self.home)]):
            self.skipTest("this machine's du does not take the options the check-up uses")
        (self.home / "Videos").mkdir()
        (self.home / "Videos" / "film.bin").write_bytes(b"\0" * (2 * 1024 * 1024))
        (self.home / "Documents").mkdir()
        (self.home / "Documents" / "note.txt").write_text("short")
        folders = [entry["folder"] for entry in checkups.disk()["facts"]["largest_folders_in_home"]]
        self.assertEqual(folders[0], "Videos")
        self.assertIn("Documents", folders)

    def test_an_unknown_checkup_is_a_key_error(self):
        with self.assertRaises(KeyError):
            checkups.run_checkup("no_such_checkup")
        with self.assertRaises(KeyError):
            checkups.run_checkup("")

    def test_the_list_of_checkups(self):
        listed = checkups.available()
        self.assertEqual([entry["name"] for entry in listed], ["slow_pc", "wifi", "disk", "crashes", "updates"])
        for entry in listed:
            self.assertEqual(set(entry), {"name", "title", "about"})
            self.assertTrue(entry["title"])
            self.assertTrue(entry["about"])
        json.dumps(listed)


class HelpersTest(CheckupTestCase):
    def test_run_gives_the_output_of_a_command(self):
        self.fake_commands({"say-hello": "echo hello"})
        self.assertEqual(checkups.run(["say-hello"]), "hello\n")

    def test_run_gives_nothing_for_a_missing_command(self):
        self.assertEqual(checkups.run(["no-such-command-anywhere"]), "")

    def test_run_keeps_what_a_slow_command_had_printed(self):
        # A large home folder can outlast the time limit of "du"; the folders
        # it had measured by then are still worth showing.
        # exec, so that the time limit ends the sleep itself and nothing
        # is left running after the test.
        self.fake_commands({"dawdle": "echo started; exec sleep 5"})
        self.assertEqual(checkups.run(["dawdle"], timeout=0.3), "started\n")

    def test_succeeds_tells_failed_from_missing(self):
        self.fake_commands({"fine": "exit 0", "broken": "echo looks fine; exit 1"})
        self.assertIs(checkups.succeeds(["fine"]), True)
        self.assertIs(checkups.succeeds(["broken"]), False)
        self.assertIsNone(checkups.succeeds(["no-such-command-anywhere"]))

    def test_read_gives_nothing_for_a_missing_file(self):
        self.assertEqual(checkups.read(str(self.home / "not-there")), "")

    def test_as_text(self):
        text = checkups.as_text({"title": "Disk space", "findings": [
            {"level": "problem", "text": "The disk is almost full.", "advice": "Empty the Recycle Bin."},
            {"level": "note", "text": "The Recycle Bin holds 2.0 GB.", "advice": ""},
            {"level": "ok", "text": "Fine otherwise."},
            {"level": "something new", "text": "A level from the future."},
        ]})
        self.assertEqual(text.splitlines(), [
            "Disk space",
            "  Problem: The disk is almost full.",
            "      Empty the Recycle Bin.",
            "  Note: The Recycle Bin holds 2.0 GB.",
            "  OK: Fine otherwise.",
            "  Note: A level from the future.",
        ])


class SlowPcTest(CheckupTestCase):
    def pc(self, total_gb=16, available_gb=12, swap_total_gb=8, swap_free_gb=8, load="0.50 0.40 0.30 1/500 1234",
           uptime_days=1, cores=4, busy=(("plasmashell", 3),), hungry=("9.0 firefox", "4.0 plasmashell", "1.0 kwin_wayland")):
        """Runs the check-up on a PC that looks like this."""
        kb = 1024 * 1024
        files = {
            "/proc/loadavg": load,
            "/proc/meminfo": (
                f"MemTotal:       {int(total_gb * kb)} kB\nMemAvailable:   {int(available_gb * kb)} kB\n"
                f"SwapTotal:      {int(swap_total_gb * kb)} kB\nSwapFree:       {int(swap_free_gb * kb)} kB\nHugePages_Total:       0\n"),
            "/proc/uptime": f"{uptime_days * 86400}.00 1000.00",
        }
        (self.home / "hungry.txt").write_text("\n".join(hungry) + "\n")
        self.fake_commands({"ps": 'cat "$HOME/hungry.txt"'})
        measured = [{"program": name, "processor_percent": percent} for name, percent in busy]
        # Measuring the processor takes a second of real time and is tested
        # on its own, in BusiestProgramsTest.
        with mock.patch.object(checkups, "read", side_effect=lambda path: files.get(path, "")), \
                mock.patch.object(checkups.os, "cpu_count", return_value=cores), \
                mock.patch.object(checkups, "busiest_programs", return_value=measured):
            result = checkups.slow_pc()
        self.assert_documented_shape("slow_pc", result)
        return result

    def test_a_pc_that_is_fine(self):
        result = self.pc()
        self.assertEqual(self.levels(result), ["ok"])
        self.assertEqual(result["facts"]["memory_total"], "16.0 GB")
        self.assertEqual(result["facts"]["memory_free_for_apps"], "12.0 GB")
        self.assertEqual(result["facts"]["swap_in_use"], "0.0 GB")
        self.assertEqual(result["facts"]["processor_cores"], 4)
        self.assertEqual(result["facts"]["days_since_restart"], 1.0)
        self.assertEqual(result["facts"]["busiest_programs"], [{"program": "plasmashell", "processor_percent": 3}])
        self.assertEqual(result["facts"]["programs_using_most_memory"][0], {"program": "firefox", "memory_percent": 9.0})

    def test_memory_almost_full_names_the_largest_programs(self):
        result = self.pc(available_gb=1)
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("1.0 GB of 16.0 GB", result["findings"][0]["text"])
        self.assertIn("firefox, plasmashell, kwin_wayland", result["findings"][0]["advice"])

    def test_memory_getting_tight(self):
        result = self.pc(available_gb=3)
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("tight", self.texts(result))

    def test_a_lot_of_swap_in_use(self):
        result = self.pc(swap_free_gb=2)
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("swap", self.texts(result))
        self.assertEqual(result["facts"]["swap_in_use"], "6.0 GB")

    def test_a_program_that_keeps_the_processor_busy(self):
        result = self.pc(busy=(("Web Content", 98), ("plasmashell", 12)))
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("Web Content is keeping the processor busy (98%)", self.texts(result))
        self.assertNotIn("plasmashell is keeping", self.texts(result))

    def test_more_work_than_the_processor_can_do(self):
        result = self.pc(load="9.00 8.00 7.00 5/500 1234", cores=4)
        self.assertIn("last 15 minutes", self.texts(result))
        self.assertEqual(result["facts"]["load_last_15_minutes"], 7.0)

    def test_a_pc_that_has_not_been_restarted_for_weeks(self):
        result = self.pc(uptime_days=30)
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("running for 30 days", self.texts(result))

    def test_a_pc_without_swap(self):
        self.assertEqual(self.levels(self.pc(swap_total_gb=0, swap_free_gb=0)), ["ok"])


class BusiestProgramsTest(CheckupTestCase):
    """busiest_programs() reads each program's processor time twice and compares."""

    TICKS = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100

    def measure(self, first, second, **options):
        """Runs it on a /proc that holds `first`, and after the wait `second`.

        Both map a process number to (name, seconds of processor time so far).
        """
        samples = [first, second]
        current = [0]

        def stat(path):
            number = path.split("/")[2]
            if number not in samples[current[0]]:
                return ""
            name, seconds = samples[current[0]][number]
            used = round(seconds * self.TICKS)
            # /proc/N/stat: number, (name), state, ten fields of no interest
            # here, then the time spent in the program and in the system.
            return f"{number} ({name}) S " + "0 " * 10 + f"{used} 0 20 0 1 0 100 0 0\n"

        def wait(seconds):
            current[0] = 1

        def listed(path):
            return sorted(set(first) | set(second)) + ["self", "cpuinfo", "meminfo"]

        with mock.patch.object(checkups, "read", side_effect=stat), \
                mock.patch.object(checkups.os, "listdir", side_effect=listed), \
                mock.patch.object(checkups.time, "sleep", side_effect=wait):
            return checkups.busiest_programs(**options)

    def test_the_busiest_come_first(self):
        busy = self.measure(
            {"100": ("firefox", 50.0), "200": ("kwin_wayland", 10.0), "300": ("bash", 2.0)},
            {"100": ("firefox", 50.4), "200": ("kwin_wayland", 10.9), "300": ("bash", 2.0)})
        self.assertEqual(busy, [
            {"program": "kwin_wayland", "processor_percent": 90},
            {"program": "firefox", "processor_percent": 40},
        ])

    def test_it_is_the_use_right_now_that_counts_not_the_total(self):
        # A day of processor time behind it, but idle at the moment.
        busy = self.measure({"100": ("baloo_file", 86400.0), "200": ("kate", 0.0)},
                            {"100": ("baloo_file", 86400.0), "200": ("kate", 0.5)})
        self.assertEqual(busy, [{"program": "kate", "processor_percent": 50}])

    def test_a_name_with_spaces_and_brackets(self):
        busy = self.measure({"100": ("Web Content", 1.0), "200": ("kworker/0:1 (events)", 1.0)},
                            {"100": ("Web Content", 2.0), "200": ("kworker/0:1 (events)", 1.5)})
        self.assertEqual([entry["program"] for entry in busy], ["Web Content", "kworker/0:1 (events)"])

    def test_more_than_one_core(self):
        busy = self.measure({"100": ("ffmpeg", 0.0)}, {"100": ("ffmpeg", 3.5)})
        self.assertEqual(busy, [{"program": "ffmpeg", "processor_percent": 350}])

    def test_the_measuring_time_is_taken_into_account(self):
        busy = self.measure({"100": ("ffmpeg", 0.0)}, {"100": ("ffmpeg", 0.25)}, seconds=0.5)
        self.assertEqual(busy, [{"program": "ffmpeg", "processor_percent": 50}])

    def test_programs_that_came_or_went_meanwhile_are_left_out(self):
        busy = self.measure({"100": ("gone", 5.0), "200": ("stays", 1.0)},
                            {"200": ("stays", 1.5), "300": ("new", 0.9)})
        self.assertEqual([entry["program"] for entry in busy], ["stays"])

    def test_the_checkup_does_not_count_itself(self):
        mine = str(os.getpid())
        busy = self.measure({mine: ("nozaos-ai", 0.0), "200": ("other", 0.0)},
                            {mine: ("nozaos-ai", 0.9), "200": ("other", 0.1)})
        self.assertEqual([entry["program"] for entry in busy], ["other"])

    def test_only_the_first_few_are_given(self):
        first = {str(number): (f"program{number}", 0.0) for number in range(100, 110)}
        second = {str(number): (f"program{number}", (number - 99) / 20) for number in range(100, 110)}
        self.assertEqual(len(self.measure(first, second)), 5)
        self.assertEqual([entry["program"] for entry in self.measure(first, second, count=2)], ["program109", "program108"])

    def test_on_this_machine(self):
        # For real, but briefly. Without /proc (not Linux) it is an empty list.
        for entry in checkups.busiest_programs(seconds=0.05):
            self.assertEqual(set(entry), {"program", "processor_percent"})
            self.assertIsInstance(entry["program"], str)
            self.assertGreaterEqual(entry["processor_percent"], 1)


class WifiTest(CheckupTestCase):
    def network(self, devices=("wlp2s0:wifi:connected:Home",), radio="enabled", connectivity="full",
                wifi_list=("*:72:Home", " :40:Neighbours"), route="default via 192.168.1.1 dev wlp2s0 proto dhcp metric 600",
                router_answers=True, names_resolve=True):
        """Runs the check-up on a network that looks like this."""
        answers = {"devices": devices, "wifi-list": wifi_list, "radio": (radio,), "connectivity": (connectivity,)}
        for name, lines in answers.items():
            (self.home / f"nmcli-{name}.txt").write_text("".join(line + "\n" for line in lines))
        self.fake_commands({
            "nmcli": 'case "$*" in'
                     ' *DEVICE,TYPE*) cat "$HOME/nmcli-devices.txt" ;;'
                     ' *IN-USE*) cat "$HOME/nmcli-wifi-list.txt" ;;'
                     ' *radio*) cat "$HOME/nmcli-radio.txt" ;;'
                     ' *CONNECTIVITY*) cat "$HOME/nmcli-connectivity.txt" ;;'
                     ' esac',
            "ip": f'echo "{route}"',
            # What ping from iputils prints, with and without an answer; the
            # address is its fifth argument (ping -c 1 -W 2 ADDRESS).
            "ping": (
                'echo "PING $5 ($5) 56(84) bytes of data."\n'
                + ('echo "64 bytes from $5: icmp_seq=1 ttl=64 time=1.21 ms"\n' if router_answers else "")
                + 'echo\necho "--- $5 ping statistics ---"\n'
                + ('echo "1 packets transmitted, 1 received, 0% packet loss, time 0ms"\nexit 0' if router_answers
                   else 'echo "1 packets transmitted, 0 received, 100% packet loss, time 0ms"\nexit 1')),
        })
        # Looking up a name would go out to the real network.
        lookup = mock.patch.object(checkups.socket, "getaddrinfo", **(
            {"return_value": [("family", "type", 6, "", ("192.0.2.1", 443))]} if names_resolve
            else {"side_effect": socket.gaierror("no such name")}))
        with lookup:
            result = checkups.wifi()
        self.assert_documented_shape("wifi", result)
        return result

    def test_without_network_manager_it_says_so(self):
        self.no_commands()
        result = checkups.wifi()
        self.assert_documented_shape("wifi", result)
        self.assertEqual(self.levels(result), ["note"])
        self.assertEqual(result["facts"], {})

    def test_connected_and_working(self):
        result = self.network()
        self.assertEqual(self.levels(result), ["ok"])
        self.assertEqual(self.texts(result), "Connected to Home and the internet is reachable.")
        self.assertEqual(result["facts"], {
            "adapters": [{"device": "wlp2s0", "type": "wifi", "state": "connected", "network": "Home"}],
            "wifi_switched_on": True, "internet_reachable": "full", "wifi_signal_percent": 72,
            "router_address": "192.168.1.1", "router_answers": True, "names_resolve": True,
        })

    def test_only_wifi_and_cable_count_as_adapters(self):
        result = self.network(devices=("lo:loopback:connected (externally):lo", "enp0s31f6:ethernet:connected:Wired connection 1",
                                       "wlp2s0:wifi:disconnected:", "virbr0:bridge:connected (externally):virbr0"))
        self.assertEqual([entry["device"] for entry in result["facts"]["adapters"]], ["enp0s31f6", "wlp2s0"])
        self.assertEqual(self.texts(result), "Connected to Wired connection 1 and the internet is reachable.")

    def test_a_weak_signal_is_mentioned(self):
        result = self.network(wifi_list=("*:20:Home",))
        self.assertEqual(self.levels(result), ["ok", "note"])
        self.assertIn("weak (20%)", self.texts(result))

    def test_no_adapter(self):
        result = self.network(devices=("lo:loopback:connected (externally):lo",), wifi_list=(), route="")
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("No network adapter", self.texts(result))

    def test_wifi_switched_off(self):
        result = self.network(devices=("wlp2s0:wifi:unavailable:",), radio="disabled", wifi_list=(), route="")
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("Wi-Fi is switched off", self.texts(result))

    def test_not_connected_to_anything(self):
        result = self.network(devices=("wlp2s0:wifi:disconnected:",), wifi_list=(" :60:Home",), route="", connectivity="none")
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("not connected to any network", self.texts(result))

    def test_connected_but_no_internet(self):
        for situation in ({"names_resolve": False}, {"connectivity": "limited"}, {"connectivity": "none"}):
            with self.subTest(situation=situation):
                result = self.network(**situation)
                self.assertEqual(self.levels(result), ["problem"])
                self.assertIn("Connected to Home, but the internet cannot be reached", self.texts(result))

    def test_a_network_that_wants_a_sign_in_first(self):
        result = self.network(connectivity="portal")
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("sign in", self.texts(result))

    # Known problem in checkups.wifi(): "router_answers" is
    # bool(run(["ping", ...])), and run() returns what a command printed
    # whether it succeeded or not. ping prints its heading and its statistics
    # also when nothing answered, so the fact is True and "the router does not
    # answer" is never found. (The other way round, a PC without ping reports
    # a router that does not answer.)
    # Remove the marker once the result of ping decides it.
    def test_a_router_that_does_not_answer(self):
        result = self.network(router_answers=False)
        self.assertIs(result["facts"]["router_answers"], False)
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("the router does not answer", self.texts(result))

    # Known problem in checkups.wifi(): its socket.setdefaulttimeout(4),
    # before the name look-up, is never undone, so after one Wi-Fi check-up
    # every socket the service opens without a time limit of its own gives up
    # after four seconds. It also does not do what it is there for:
    # getaddrinfo() is not governed by that limit. Remove the marker once the
    # check-up leaves the limit as it found it.
    def test_the_time_limit_of_other_sockets_is_left_alone(self):
        socket.setdefaulttimeout(None)
        self.network()
        self.assertIsNone(socket.getdefaulttimeout())

    # Known problem in checkups.wifi(): nmcli's terse output writes a colon
    # inside a name as "\:", and the list of adapters is split at every
    # colon, so a network called "Home:5G" is reported as "Home\".
    # Remove the marker once the name comes through whole.
    def test_a_network_name_with_a_colon_in_it(self):
        result = self.network(devices=("wlp2s0:wifi:connected:Home\\:5G",), wifi_list=("*:72:Home\\:5G",))
        self.assertEqual(result["facts"]["adapters"][0]["network"], "Home:5G")


class DiskTest(CheckupTestCase):
    Usage = collections.namedtuple("Usage", "total used free")

    def disk(self, total_gb=500, free_gb=200, folders=(("Videos", 3), ("Documents", 1)), trash_gb=0):
        """Runs the check-up on a disk that looks like this."""
        lines = [f"{int(size * GB)}\t{self.home}/{name}" for name, size in folders]
        # Like the real du, the folder that was asked about comes last.
        lines.append(f"{int(sum(size for _, size in folders) * GB)}\t{self.home}")
        (self.home / "du-folders.txt").write_text("\n".join(lines) + "\n")
        (self.home / "du-trash.txt").write_text(f"{int(trash_gb * GB)}\t{self.home}/.local/share/Trash\n")
        # The check-up asks du twice; only the question about the bin uses -s.
        self.fake_commands({"du": 'case "$1" in -s) cat "$HOME/du-trash.txt" ;; *) cat "$HOME/du-folders.txt" ;; esac'})
        usage = self.Usage(int(total_gb * GB), int((total_gb - free_gb) * GB), int(free_gb * GB))
        with mock.patch.object(checkups.shutil, "disk_usage", return_value=usage):
            result = checkups.disk()
        self.assert_documented_shape("disk", result)
        return result

    def test_plenty_of_room(self):
        result = self.disk()
        self.assertEqual(self.levels(result), ["ok"])
        self.assertEqual(result["facts"], {
            "disk_size": "500.0 GB", "disk_free": "200.0 GB", "disk_free_percent": 40,
            "largest_folders_in_home": [{"folder": "Videos", "size": "3.0 GB"}, {"folder": "Documents", "size": "1.0 GB"}],
            "recycle_bin": "0.0 GB",
        })

    def test_filling_up(self):
        result = self.disk(free_gb=75)
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("filling up: 75.0 GB free of 500.0 GB", self.texts(result))

    def test_almost_full(self):
        result = self.disk(free_gb=20)
        self.assertEqual(self.levels(result), ["problem"])
        self.assertIn("almost full", self.texts(result))
        self.assertIn("Recycle Bin", result["findings"][0]["advice"])

    def test_a_full_recycle_bin_is_mentioned(self):
        result = self.disk(trash_gb=2.5)
        self.assertEqual(self.levels(result), ["ok", "note"])
        self.assertIn("The Recycle Bin holds 2.5 GB", self.texts(result))

    def test_a_very_large_folder_is_mentioned(self):
        result = self.disk(folders=(("Documents", 1), ("Videos", 120), ("Music", 8)))
        self.assertEqual(self.levels(result), ["ok", "note"])
        self.assertIn("largest folder in your home is Videos (120.0 GB)", self.texts(result))
        self.assertEqual([entry["folder"] for entry in result["facts"]["largest_folders_in_home"]], ["Videos", "Music", "Documents"])

    def test_only_the_six_largest_folders_are_listed(self):
        result = self.disk(folders=tuple((f"Folder {number}", number) for number in range(1, 10)))
        listed = [entry["folder"] for entry in result["facts"]["largest_folders_in_home"]]
        self.assertEqual(listed, ["Folder 9", "Folder 8", "Folder 7", "Folder 6", "Folder 5", "Folder 4"])


class CrashesTest(CheckupTestCase):
    def crashes(self, output):
        (self.home / "coredumps.txt").write_text(output)
        self.fake_commands({"coredumpctl": 'cat "$HOME/coredumps.txt"'})
        result = checkups.crashes()
        self.assert_documented_shape("crashes", result)
        return result

    def test_no_crashes(self):
        for output in ("", "[]\n"):
            with self.subTest(output=output):
                result = self.crashes(output)
                self.assertEqual(self.levels(result), ["ok"])
                self.assertEqual(result["facts"], {"crashes_in_the_last_week": []})

    def test_crashes_are_counted_per_program(self):
        day = 1_766_000_000_000_000  # microseconds, as coredumpctl gives them
        result = self.crashes(json.dumps([
            {"time": day, "pid": 1, "exe": "/usr/lib64/firefox/firefox", "corefile": "present"},
            {"time": day + 5_000_000, "pid": 2, "exe": "/usr/bin/kate"},
            {"time": day + 9_000_000, "pid": 3, "exe": "/usr/lib64/firefox/firefox"},
            {"time": day + 7_000_000, "pid": 4, "exe": "/usr/lib64/firefox/firefox"},
        ]))
        self.assertEqual(self.levels(result), ["problem", "note"])
        self.assertEqual(result["findings"][0]["text"], "firefox crashed 3 times in the last week.")
        self.assertTrue(result["findings"][0]["advice"])
        self.assertEqual(result["findings"][1]["text"], "kate crashed once in the last week.")
        listed = result["facts"]["crashes_in_the_last_week"]
        self.assertEqual([(entry["program"], entry["times"]) for entry in listed], [("firefox", 3), ("kate", 1)])
        # A date and a time, of the latest crash.
        self.assertRegex(listed[0]["last"], r"^\d{4}-\d\d-\d\d \d\d:\d\d$")

    def test_only_the_five_worst_are_findings_but_all_are_facts(self):
        entries = [{"time": 1_766_000_000_000_000, "exe": f"/usr/bin/app{number}"} for number in range(8)]
        result = self.crashes(json.dumps(entries))
        self.assertEqual(len(result["findings"]), 5)
        self.assertEqual(len(result["facts"]["crashes_in_the_last_week"]), 8)

    def test_output_that_is_not_json_counts_as_no_crashes(self):
        self.assertEqual(self.levels(self.crashes("No coredumps found.\n")), ["ok"])


class UpdatesTest(CheckupTestCase):
    BOOTED = {"booted": True, "version": "45.20261220.0", "checksum": "aaa"}
    STAGED = {"staged": True, "version": "45.20261223.0", "checksum": "bbb"}
    PREVIOUS = {"version": "45.20261210.0", "checksum": "ccc"}

    def updates(self, deployments, timer="enabled", raw=None):
        (self.home / "status.json").write_text(raw if raw is not None else json.dumps({"deployments": deployments}))
        self.fake_commands({"rpm-ostree": 'cat "$HOME/status.json"', "systemctl": f"echo {timer}"})
        result = checkups.updates()
        self.assert_documented_shape("updates", result)
        return result

    def test_up_to_date(self):
        result = self.updates([self.BOOTED, self.PREVIOUS])
        self.assertEqual(self.levels(result), ["ok"])
        self.assertEqual(result["facts"]["version_in_use"], "45.20261220.0")
        self.assertNotIn("version_waiting_for_restart", result["facts"])
        self.assertIs(result["facts"]["previous_version_kept"], True)
        self.assertIs(result["facts"]["automatic_updates"], True)

    def test_an_update_is_waiting_for_a_restart(self):
        result = self.updates([self.STAGED, self.BOOTED])
        self.assertEqual(self.levels(result), ["note"])
        self.assertIn("starts the next time you restart", self.texts(result))
        self.assertEqual(result["facts"]["version_waiting_for_restart"], "45.20261223.0")
        self.assertEqual(result["facts"]["version_in_use"], "45.20261220.0")
        self.assertIs(result["facts"]["previous_version_kept"], False)

    def test_automatic_updates_switched_off(self):
        result = self.updates([self.BOOTED], timer="disabled")
        self.assertEqual(self.levels(result), ["ok", "note"])
        self.assertIn("Automatic updates are switched off", self.texts(result))
        self.assertIs(result["facts"]["automatic_updates"], False)

    def test_a_status_that_cannot_be_read(self):
        for raw in ("", "error: not an ostree system\n", "{}"):
            with self.subTest(raw=raw):
                result = self.updates([], raw=raw)
                self.assertEqual(self.levels(result), ["note"])
                self.assertIn("could not be read", self.texts(result))


if __name__ == "__main__":
    unittest.main()
