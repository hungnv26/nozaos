"""What the report tests share.

Importing this module is the first thing every test file does. It points
the folders the report tool reads and writes (settings, what it remembers)
at a throwaway place, takes the address reports go to from an empty file
instead of the system's, and keeps the texts in English.

It also watches the network. Python tells an "audit hook" about every
connection, look-up of a name and command that is started; `network()`
gives what was seen while a piece of code ran. That is how the tests prove
that nothing is sent, and not even tried, when there is no address or the
person has not said yes.

Run the tests from the top of the repo:

    PYTHONPATH=system_files/usr/lib/nozaos-report:system_files/usr/lib/nozaos-ai \
        python3 -m unittest discover -s tests/report
"""

import atexit
import contextlib
import importlib.util
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
SHIPPED_CONF = REPO / "system_files/usr/share/nozaos/report.conf"

NETWORK_EVENTS = ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
                  "socket.sendto", "socket.sendmsg", "urllib.Request")

_watching = []
_lock = threading.Lock()


def _audit(event, arguments):
    if not _watching:
        return
    if event in NETWORK_EVENTS:
        seen = (event, repr(arguments[1:] if event.startswith("socket.") and event != "socket.getaddrinfo" else arguments))
    elif event == "subprocess.Popen":
        seen = (event, repr(arguments[1]))
    else:
        return
    with _lock:
        for record in _watching:
            record.append(seen)


sys.addaudithook(_audit)


class Seen(list):
    """What was seen while watching: (event, details) pairs."""

    def connections(self):
        return [entry for entry in self if entry[0] in NETWORK_EVENTS]

    def commands(self):
        return [entry[1] for entry in self if entry[0] == "subprocess.Popen"]


@contextlib.contextmanager
def network():
    """Watches every connection, look-up and command, in every thread."""
    record = Seen()
    with _lock:
        _watching.append(record)
    try:
        yield record
    finally:
        with _lock:
            _watching.remove(record)


def safe_environment(home):
    """The environment that keeps the tool inside the folder `home`."""
    home = pathlib.Path(home)
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_STATE_HOME": str(home / ".local" / "state"),
        # Instead of /usr/share/locale: English, whatever the language of
        # whoever runs the tests. test_i18n.py tries Vietnamese.
        "NOZAOS_LOCALE_DIR": str(home / "no-translations"),
        # Instead of /usr/share/nozaos/report.conf and /etc/nozaos/report.conf.
        "NOZAOS_REPORT_CONF_FILES": str(home / "report.conf"),
        "LANG": "C.UTF-8",
    }


_first_home = tempfile.mkdtemp(prefix="nozaos-report-tests-")
atexit.register(shutil.rmtree, _first_home, ignore_errors=True)
os.environ.update(safe_environment(_first_home))
for _name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
    os.environ.pop(_name, None)


class ReportTestCase(unittest.TestCase):
    """A test with a home folder of its own, removed afterwards."""

    maxDiff = None

    def setUp(self):
        self.home = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-report-test-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        before = {name: os.environ.get(name) for name in safe_environment(self.home)}
        os.environ.update(safe_environment(self.home))
        self.addCleanup(self._restore, before)

    @staticmethod
    def _restore(before):
        for name, value in before.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def set_address(self, address):
        """What the system's settings would say about where reports go."""
        (self.home / "report.conf").write_text(f"address = {address}\n", encoding="utf-8")

    def assertNoConnection(self, seen):
        self.assertEqual(seen.connections(), [], "a network connection was tried")


def load_receiver():
    spec = importlib.util.spec_from_file_location("nozaos_report_receiver", REPO / "server/report-receiver/receiver.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def running_receiver(folder):
    """The receiver from server/report-receiver, on this computer only.
    Yields (its address, its folder, the server)."""
    receiver = load_receiver()
    server = receiver.make_server(folder, port=0)
    # Its log lines, kept here instead of printed among the test results.
    server.log = []
    server.RequestHandlerClass.note = lambda handler, status, size=0: server.log.append(
        f"{handler.command} {handler.path} {status} {size}")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", pathlib.Path(folder), server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


# -- a made-up PC -------------------------------------------------------------
# Everything here is invented. The names are chosen to be awkward: an account
# name that is an everyday English word, a real name with Vietnamese marks,
# network names with spaces.
USER = "an"
REAL_NAME = "Ngô Văn An"
HOME = "/var/home/an"
HOST = "may-cua-an"
NETWORKS = ["Nhà Ngô 5G", "Quán Cà Phê Sáng", "Wired connection 1"]
NEIGHBOURS = ["Nhà Ngô 5G", "FPT Telecom-4F2A", "Linh & Hùng"]

OS_RELEASE = """NAME="NozaOS"
VERSION="0.1 (built on Fedora 45)"
ID=fedora-remix
VERSION_ID=45
PRETTY_NAME="NozaOS 0.1"
IMAGE_ID=nozaos
IMAGE_VERSION=0.1
DEFAULT_HOSTNAME="nozaos"
"""

RPM_OSTREE = """{"deployments": [
 {"booted": true, "version": "45.20261223.0", "timestamp": 1798000000,
  "container-image-reference": "ostree-image-signed:docker://ghcr.io/someone/nozaos:latest",
  "checksum": "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c4b5a69788796a5b4c3d2e1f0"},
 {"booted": false, "version": "45.20261220.0", "timestamp": 1797700000}
]}"""

SESSION_JOURNAL = """Dec 23 09:14:02 kwin_wayland[1412]: kwin_core: Failed to open /var/home/an/Tài liệu/Thuế 2025/tờ khai.pdf: Permission denied
Dec 23 09:14:05 plasmashell[1533]: file:///var/home/an/Ảnh/Đám cưới/IMG_0042.JPG could not be loaded
Dec 23 09:15:11 kdeconnectd[1602]: Device "Điện thoại của Ngô Văn An" at 192.168.1.23 (a4:5e:60:c1:22:9f) is not paired
Dec 23 09:15:40 thunderbird[2210]: Login failed for van.an.ngo@example.vn on imap.example.vn
Dec 23 09:16:02 firefox[2301]: GET https://accounts.example.com/oauth?client_id=778899&token=s3cr3tvalue#state=xyz failed
Dec 23 09:16:30 nextcloud[2399]: Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbiJ9.c2lnbmF0dXJlLXZhbHVl
Dec 23 09:17:00 app[2400]: api_key=sk-live-9f8e7d6c5b4a39281706f5e4 password: mèo-con-2025
Dec 23 09:17:20 sshd-session[2500]: Accepted publickey for an from fe80::1c2d:3e4f:5a6b:7c8d%wlp59s0 port 50122
Dec 23 09:17:45 systemd[1287]: app-org.kde.konsole-3a5b8c9d0e1f4a2b8c7d6e5f4a3b2c1d.scope: Consumed 1.2s
Dec 23 09:18:00 kwin_wayland[1412]: an error occurred in the window manager while scanning outputs
Dec 23 09:18:30 wine[2600]: err:module could not load C:\\users\\an\\Documents\\Hợp đồng thuê nhà.docx"""

SYSTEM_JOURNAL = """Dec 23 09:10:01 kernel: usb 1-2: SerialNumber: 4C530001230915118402
Dec 23 09:10:02 kernel: nvme nvme0: serial PF1Z4K7Q, uuid 6f9619ff-8b86-d011-b42d-00c04fc964ff
Dec 23 09:10:09 NetworkManager[901]: <warn> device (wlp59s0): Activation: (wifi) association took too long, failing activation of "Nhà Ngô 5G"
Dec 23 09:10:15 wpa_supplicant[955]: wlp59s0: CTRL-EVENT-SSID-TEMP-DISABLED ssid="FPT Telecom-4F2A" bssid=00:1d:aa:9c:44:10
Dec 23 09:10:20 systemd-logind[880]: New session 3 of user an.
Dec 23 09:10:21 sddm-helper[1200]: pam_unix(sddm:session): session opened for user an(uid=1000) by an(uid=0)
Dec 23 09:11:00 sudo[1900]:       an : TTY=pts/1 ; PWD=/var/home/an/Công việc ; USER=root ; COMMAND=/usr/bin/dmesg
Dec 23 09:11:30 avahi-daemon[870]: Host name conflict, retrying with may-cua-an-2
Dec 23 09:12:00 systemd[1]: run-media-an-USB\\x20AN.mount: Failed with result 'exit-code'.
Dec 23 09:12:10 udisksd[990]: Mounted /dev/sdb1 at /run/media/an/USB AN/Sổ đỏ/scan 01.png
Dec 23 09:12:30 kernel: machine-id d41d8cd98f00b204e9800998ecf8427e mismatch"""

# What must never be in a report made from the PC above.
PERSONAL = [
    "Ngô Văn An", "Ngô", "Văn An", "/var/home/an", "/home/an", "may-cua-an", "Nhà Ngô 5G", "Quán Cà Phê Sáng",
    "FPT Telecom-4F2A", "Linh & Hùng", "Tài liệu", "Thuế 2025", "tờ khai", "Đám cưới", "IMG_0042",
    "192.168.1.23", "a4:5e:60:c1:22:9f", "00:1d:aa:9c:44:10", "van.an.ngo", "client_id", "s3cr3tvalue",
    "state=xyz", "eyJhbGciOiJIUzI1NiJ9", "sk-live", "mèo-con", "fe80::", "3a5b8c9d0e1f4a2b", "Hợp đồng", "thuê nhà",
    "4C530001230915118402", "PF1Z4K7Q", "6f9619ff", "Công việc", "việc", "USB AN", "USB\\x20AN", "Sổ đỏ", "scan 01",
    "d41d8cd98f00b204e9800998ecf8427e", "user an", "for an ", "Ảnh cưới", "ghcr.io", "someone",
    "0f1e2d3c4b5a6978",
]


class FakeSystem:
    """A made-up PC for collect.collect(). It writes down everything that
    was read and every command that was run."""

    def __init__(self, **changes):
        self.files = {
            "/etc/os-release": OS_RELEASE,
            "/sys/class/dmi/id/sys_vendor": "LENOVO\n",
            "/sys/class/dmi/id/product_name": "20KFS0PL00\n",
            "/sys/class/dmi/id/product_version": "ThinkPad X280\n",
            "/proc/cpuinfo": "processor\t: 0\nmodel name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz\n",
            "/proc/meminfo": "MemTotal:        7989012 kB\nMemFree:          123456 kB\n",
            "/etc/hostname": HOST + "\n",
            # Present on the made-up PC, and never to be read:
            "/etc/machine-id": "d41d8cd98f00b204e9800998ecf8427e\n",
            "/sys/class/dmi/id/product_serial": "PF1Z4K7Q\n",
            "/sys/class/dmi/id/product_uuid": "6f9619ff-8b86-d011-b42d-00c04fc964ff\n",
            "/sys/class/dmi/id/board_serial": "L1HF8A200ZZ\n",
        }
        self.commands = {
            ("bootc", "status"): "",  # wants an administrator
            ("rpm-ostree", "status"): RPM_OSTREE,
            ("journalctl", "--user"): SESSION_JOURNAL,
            ("journalctl", "--system"): SYSTEM_JOURNAL,
            ("systemctl", "--user"): "app-firefox@3f2a.service loaded failed failed Firefox\n",
            ("systemctl", "--system"): "● run-media-an-USB\\x20AN.mount loaded failed failed /run/media/an/USB AN\n",
            ("nmcli", "connection"): "\n".join(NETWORKS) + "\n",
            ("nmcli", "device"): "\n".join(NEIGHBOURS) + "\n",
        }
        self.environment = {"LANG": "vi_VN.UTF-8"}
        self.drivers = ["i915"]
        self.who = (USER, REAL_NAME, [HOME, "/home/an"])
        self.host = HOST
        self.findings = [
            {"text": "Wi-Fi and network\n  OK: Connected to Nhà Ngô 5G and the internet is reachable.",
             "hide": [("Nhà Ngô 5G", "[network]")]},
            {"text": "Disk space\n  Note: The largest folder in your home is Ảnh cưới (12.0 GB).",
             "hide": [("Ảnh cưới", "[folder]")]},
        ]
        self.read_paths, self.ran = [], []
        for name, value in changes.items():
            setattr(self, name, value)

    def run(self, command, timeout=10):
        self.ran.append(list(command))
        for (program, word), output in self.commands.items():
            if command[0] == program and word in command:
                return output
        return ""

    def read(self, path):
        self.read_paths.append(path)
        return self.files.get(path, "")

    def environ(self, name):
        return self.environment.get(name, "")

    def graphics_drivers(self):
        return list(self.drivers)

    def account(self):
        return self.who

    def host_name(self):
        return self.host

    def checkups(self):
        return self.findings
