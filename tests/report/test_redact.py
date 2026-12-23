"""Tests for nozaos_report.redact: what is personal goes, the rest stays.

The samples are invented and chosen to be nasty: an account name that is an
everyday word, Vietnamese names with their marks and without, names with
spaces, things that look like addresses and are not.
"""

import unicodedata
import unittest

import support  # noqa: F401  (keeps the tests in a throwaway folder)
from nozaos_report.redact import Identity, Redactor, looks_random, without_marks

AN = Identity(user="an", real_name="Ngô Văn An", homes=["/var/home/an", "/home/an"], host="may-cua-an",
              networks=["Nhà Ngô 5G", "Home", "Wired connection 1", "an"])
BRIAN = Identity(user="brianngo", real_name="Brian Ngo", homes=["/var/home/brianngo"], host="ThinkPad-X280.lan",
                 networks=["Tầng 3 - Văn phòng", "cafe:wifi"])


class Cases(unittest.TestCase):
    identity = AN

    def setUp(self):
        self.redactor = Redactor(self.identity)

    def check(self, pairs):
        for text, wanted in pairs:
            with self.subTest(text=text):
                self.assertEqual(self.redactor.clean(text), wanted)

    def unchanged(self, texts):
        self.check([(text, text) for text in texts])


class AccountNameThatIsAWord(Cases):
    def test_ordinary_words_are_left_whole(self):
        self.unchanged([
            "an error occurred in the manager while scanning",
            "Cannot plan a banana scan: an unexpected answer, and an hour later an other",
            "KWin::Wayland an output was removed",
            "the man page of an and",
            "An toàn là trên hết; anh An ăn cơm",  # Vietnamese words and a given name alone
        ])

    def test_the_name_goes_where_it_is_a_name(self):
        self.check([
            ("session opened for user an(uid=1000) by an(uid=0)",
             "session opened for user [user](uid=1000) by [user](uid=0)"),
            ("New session 3 of user an.", "New session 3 of user [user]."),
            ("USER=an LOGNAME=an", "USER=[user] LOGNAME=[user]"),
            ('acct="an" exe="/usr/bin/sudo"', 'acct="[user]" exe="/usr/bin/sudo"'),
            ("uid=1000(an) gid=1000(an) groups=1000(an),10(wheel)",
             "uid=1000([user]) gid=1000([user]) groups=1000([user]),10(wheel)"),
            ("ssh an@nozaos", "ssh [user]@nozaos"),
            ("sudo[1900]:       an : TTY=pts/1 ; PWD=/var/home/an/Công việc ; USER=root ; COMMAND=/usr/bin/ls",
             "sudo[1900]:       [user] : TTY=pts/1 ; PWD=[removed] ; USER=root ; COMMAND=/usr/bin/ls"),
            ("Accepted publickey for an from 10.0.0.7 port 50122", "Accepted publickey for [user] from [ip] port 50122"),
            ("/var/lib/AccountsService/users/an", "/var/lib/AccountsService/users/[user]"),
            ("~an/bin", "~[user]/bin"),
            ("owner 'an' has no rights", "owner '[user]' has no rights"),
        ])

    def test_a_network_called_like_a_word(self):
        # "Home" and "an" are networks of this PC, and words.
        self.check([
            ("ssid=Home", "ssid=[network]"),
            ("Connected to Home and the internet is reachable.", "Connected to [network] and the internet is reachable."),
            ('failing activation of "Home"', 'failing activation of "[network]"'),
            ("connection 'an' deactivated", "connection '[network]' deactivated"),
        ])
        self.unchanged(["Home directory not found", "Go Home, an owl said"])


class LongerNames(Cases):
    identity = BRIAN

    def test_account_name(self):
        self.check([
            ("brianngo logged in", "[user] logged in"),
            ("BRIANNGO_backup and brianngo2", "[user]_backup and [user]2"),
            ("org.kde.brianngo.thing", "org.kde.[user].thing"),
        ])

    def test_real_name(self):
        self.check([
            ("Hello Brian Ngo!", "Hello [name]!"),
            ("brian.ngo, BRIAN_NGO, BrianNgo", "[name], [name], [user]"),  # the last is the account name too
            ("Brian's phone", "[name]'s phone"),
            ("Mr Ngo called", "Mr [name] called"),
        ])
        self.unchanged(["Brianna and Ngoc are other people", "the brain"])

    def test_pc_name(self):
        self.check([
            ("thinkpad-x280.lan: link up", "[pc]: link up"),
            ("host ThinkPad-X280 said", "host [pc] said"),
            ("retrying with ThinkPad-X280-2", "retrying with [pc]-2"),
        ])

    def test_network_names(self):
        self.check([
            ("Connected to Tầng 3 - Văn phòng and the internet", "Connected to [network] and the internet"),
            ('ssid="cafe:wifi"', 'ssid="[network]"'),
            ("device (wlp2s0): Activation: successful (Tầng 3 - Văn phòng)", "device (wlp2s0): Activation: successful ([network])"),
        ])


class VietnameseNames(Cases):
    def test_with_marks_and_without(self):
        self.check([
            ("Xin chào Ngô Văn An", "Xin chào [name]"),
            ("xin chao ngo van an", "xin chao [name]"),
            ("NGÔ VĂN AN", "[name]"),
            ("Ngô ơi", "[name] ơi"),
            ("máy của Văn", "máy của [name]"),
            ("ngovanan@", "[name]@"),
        ])

    def test_marks_written_as_separate_characters(self):
        loose = unicodedata.normalize("NFD", "Điện thoại của Ngô Văn An")
        self.assertNotEqual(loose, "Điện thoại của Ngô Văn An")
        self.assertEqual(self.redactor.clean(loose), "Điện thoại của [name]")

    def test_the_account_name_inside_other_words(self):
        # "ản", "ân", "ăn" start with other letters than "a"; so does "an"
        # with a mark written after it.
        self.unchanged(["bản quyền", "hân hạnh", "ăn cơm", "màn hình", "user ấn"])
        self.assertEqual(self.redactor.clean(unicodedata.normalize("NFD", "hàn")), "hàn")
        self.assertEqual(self.redactor.clean(unicodedata.normalize("NFD", "user ản")),
                         unicodedata.normalize("NFC", "user ản"))

    def test_without_marks(self):
        self.assertEqual(without_marks("Ngô Văn Đức"), "Ngo Van Duc")
        self.assertEqual(without_marks("Trần Thị Hồng Nhung"), "Tran Thi Hong Nhung")

    def test_a_name_that_is_all_everyday_words(self):
        redactor = Redactor(Identity(user="test", real_name="Test User", host="nozaos"))
        text = "Test user: the test of NozaOS failed for user root on nozaos"
        self.assertEqual(redactor.clean(text), "[name]: the test of NozaOS failed for user root on nozaos")


class Paths(Cases):
    def test_home_folder(self):
        self.check([
            ("Failed to open /var/home/an/Tài liệu/Thuế 2025/tờ khai.pdf: Permission denied",
             "Failed to open ~/[removed].pdf: Permission denied"),
            ("cp /home/an/a.txt /home/an/b.txt", "cp ~/[removed].txt ~/[removed].txt"),
            ('open("/home/an/Ảnh cưới/IMG 0001.JPG") failed', 'open("~/[removed].JPG") failed'),
            ("file '/home/an/a b/c d' is gone", "file '~/[removed]' is gone"),
            ("HOME=/var/home/an", "HOME=~"),
            ("in /home/an", "in ~"),
            ("/home/an/", "~/"),
            ("~/Documents/secret plan.odt was moved", "~/[removed].odt was moved"),
            ("file:///home/an/T%C3%A0i%20li%E1%BB%87u/x.pdf", "file://~/[removed].pdf"),
            ("/sysroot/ostree/deploy/default/var/home/an/.bashrc", "~/[removed]"),
            ("/home/an/archive.tar.gz", "~/[removed].gz"),
        ])

    def test_another_persons_home(self):
        self.check([("/home/linh/Nhật ký/2026.md", "~/[removed].md"), ("/var/home/khách/x", "~/[removed]")])

    def test_folders_every_pc_has_keep_their_name_only(self):
        self.check([
            ("/var/home/an/.config/kwinrc: parse error", "~/.config/[removed]: parse error"),
            ("~/.local/share/Trash/files/hợp đồng.pdf", "~/.local/[removed].pdf"),
            ("/home/an/.var/app/org.mozilla.firefox/cache2/entries/A1B2", "~/.var/[removed]"),
            ("/home/an/.config", "~/.config"),
        ])

    def test_plugged_in_drives(self):
        self.check([
            ("Mounted /dev/sdb1 at /run/media/an/USB AN/Sổ đỏ/scan 01.png", "Mounted /dev/sdb1 at [drive]/[removed].png"),
            ("/media/an/KINGSTON", "[drive]/[removed]"),
            ("run-media-an-USB\\x20AN.mount: Failed", "run-media-[removed].mount: Failed"),
            ("var-home-an-Private.mount failed", "var-home-[removed].mount failed"),
        ])

    def test_windows_programs(self):
        self.check([
            ("could not load C:\\users\\an\\Documents\\Hợp đồng thuê nhà.docx", "could not load ~/[removed].docx"),
            ("Z:\\home\\an\\Tải về\\cài đặt.exe", "~/[removed].exe"),
        ])

    def test_paths_that_are_nobodys(self):
        self.unchanged([
            "/usr/lib64/qt6/plugins/platforms/libqwayland.so: cannot open",
            "/etc/xdg/kwinrc",
            "see https://example.org/home/news/today.html",
            "about ~5 minutes; file~ kept",
            "/run/user/1000/wayland-0",
        ])


class Addresses(Cases):
    def test_mail(self):
        self.check([
            ("Login failed for van.an.ngo@example.vn on imap", "Login failed for [email] on imap"),
            ("mailto:a+b@sub.example.co.uk,", "mailto:[email],"),
            ("<nguyễn@ví-dụ.vn>", "<[email]>"),
        ])
        self.unchanged([
            "user@1000.service: Failed", "getty@tty1.service", "systemd-fsck@dev-sda1.service",
            "icon@2x.png", "Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz", "a @ b",
        ])

    def test_ipv4(self):
        self.check([
            ("addr 192.168.1.23 port 22", "addr [ip] port 22"),
            ("10.0.0.1:8080", "[ip]:8080"),
            ("from 203.0.113.9, 198.51.100.77.", "from [ip], [ip]."),
            ("src=172.16.5.4/24", "src=[ip]/24"),
        ])
        self.unchanged([
            "127.0.0.1:11434 refused", "listening on 0.0.0.0", "kernel 6.17.4-200.fc45.x86_64",
            "version v1.2.3.4", "999.1.1.1", "Mesa 25.3.1", "45.20261223.0", "1.2.3.4.5",
        ])

    def test_ipv6(self):
        self.check([
            ("from fe80::1c2d:3e4f:5a6b:7c8d%wlp59s0 port 1", "from [ip] port 1"),
            ("2001:db8::1: connection refused", "[ip]: connection refused"),
            ("[2001:db8:0:1::42]:443", "[[ip]]:443"),
            ("::ffff:192.168.1.5", "[ip]"),
            ("2001:0db8:85a3:0000:0000:8a2e:0370:7334", "[ip]"),
        ])
        self.unchanged([
            "[::1]:8080", "at 12:34:56 today", "std::vector<int>", "QObject::connect: no such signal",
            "KWin::Workspace::self()", "ratio 16:9", "a: b: c", "::",
        ])

    def test_mac(self):
        self.check([
            ("associated with a4:5e:60:c1:22:9f: link up", "associated with [mac]: link up"),
            ("bssid=00:1D:AA:9C:44:10", "bssid=[mac]"),
            ("A4-5E-60-C1-22-9F", "[mac]"),
            ("Device 00:1d:aa:9c:44:10 Loa của An", "Device [mac] Loa của An"),
            ("fingerprint 3a:5b:8c:9d:0e:1f:4a:2b:8c:7d:6e:5f", "fingerprint [removed]"),
        ])
        self.unchanged(["at 09:14:02", "2026-12-23 09:14:02"])

    def test_web_addresses(self):
        self.check([
            ("GET https://accounts.example.com/oauth?client_id=778899&token=s3cr3t#state=xyz failed",
             "GET https://accounts.example.com/oauth?[removed] failed"),
            ("https://example.com/page#access_token=abc", "https://example.com/page#[removed]"),
            ("ftp://anh:m4tkhau@files.example.com/pub", "ftp://[removed]@files.example.com/pub"),
            ("smb://server/share/x?y", "smb://server/share/x?[removed]"),
        ])
        self.unchanged(["https://example.org/docs/page.html.", "see http://example.org"])


class Secrets(Cases):
    def test_named_secrets(self):
        self.check([
            ("api_key=sk-live-9f8e7d6c5b4a39281706f5e4 next", "api_key=[removed] next"),
            ("password: mèo-con-2025", "password: [removed]"),
            ('{"access_token": "abc.def", "user": "x"}', '{"access_token": [removed], "user": "x"}'),
            ("WIFI_PSK='mật khẩu nhà'", "WIFI_PSK=[removed]"),
            ("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbiJ9.c2lnbmF0dXJl", "Authorization: Bearer [removed]"),
            ("authorization: Basic YW46bWF0a2hhdQ==", "authorization: Basic [removed]"),
            ("X-Api-Key: 12345", "X-Api-Key: [removed]"),
        ])
        self.unchanged(["tokens: 5 of 10 used", "the password dialog was closed", "tokenizer started"])

    def test_things_that_look_like_keys(self):
        self.check([
            ("key aB3dE5fG7hI9jK1lM3nO5pQ7 loaded", "key [removed] loaded"),
            ("ghp_abcdefghijklmnopqrstuvwxyz0123456789", "[removed]"),
            ("AKIAIOSFODNN7EXAMPLE", "[removed]"),
            ("checksum 0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c4b5a69788796a5b4c3d2e1f0", "checksum [removed]"),
            ("app-org.kde.konsole-3a5b8c9d0e1f4a2b8c7d6e5f4a3b2c1d.scope", "app-org.kde.konsole-[removed].scope"),
            ("QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco", "[removed]"),
            ("dGhpcyBpcyBhIHNlY3JldCB2YWx1ZSBmb3IgdGVzdHM=", "[removed]"),
        ])
        self.assertEqual(
            self.redactor.clean("-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaA\nAAAA\n-----END OPENSSH PRIVATE KEY-----\nnext"),
            "[key removed]\nnext")

    def test_long_names_are_not_keys(self):
        self.unchanged([
            "NetworkManagerSettingsConnection12", "xdg-desktop-portal-kde-6.8.1", "KF6WindowSystemKWaylandPlugin2",
            "plasma_applet_org_kde_plasma_systemtray", "org.freedesktop.NetworkManager.Settings.Connection",
            "/org/freedesktop/NetworkManager/ActiveConnection/12", "snd_hda_codec_realtek_generic_driver",
            "INTERNATIONALIZATIONANDLOCALIZATION", "0x00007f3a2c001000",
        ])
        self.assertFalse(looks_random("AVeryLongCamelCaseIdentifierName"))
        self.assertTrue(looks_random("k3j9x0q2m5n8p1r4t7v6w2y9"))

    def test_numbers_that_identify(self):
        self.check([
            ("uuid 6f9619ff-8b86-d011-b42d-00c04fc964ff", "uuid [id]"),
            ("/dev/disk/by-uuid/6F9619FF-8B86-D011-B42D-00C04FC964FF", "/dev/disk/by-uuid/[id]"),
            ("machine-id d41d8cd98f00b204e9800998ecf8427e", "machine-id [removed]"),
            ("usb 1-2: SerialNumber: 4C530001230915118402", "usb 1-2: SerialNumber: [removed]"),
            ("nvme0: serial PF1Z4K7Q, fw 1.0", "nvme0: serial [removed], fw 1.0"),
            ("Serial Number: R90XYZ12", "Serial Number: [removed]"),
            ("S/N: CN-0ABC-12345", "S/N: [removed]"),
        ])
        self.unchanged(["serial8250: ttyS0 at I/O 0x3f8", "serial console enabled", "serial port opened"])


class TheWhole(Cases):
    def test_the_same_every_time(self):
        text = support.SESSION_JOURNAL + "\n" + support.SYSTEM_JOURNAL
        first = self.redactor.clean(text)
        self.assertEqual(first, self.redactor.clean(text))
        self.assertEqual(first, Redactor(AN).clean(text))
        # What is already clean stays as it is.
        self.assertEqual(self.redactor.clean(first), first)

    def test_control_characters_go(self):
        self.assertEqual(self.redactor.clean("\x1b[31mred\x1b[0m\x00 text\r\nnext\ttab"), "red text\nnext\ttab")

    def test_nothing_in_nothing_out(self):
        self.assertEqual(self.redactor.clean(""), "")
        self.assertEqual(self.redactor.clean(None), "")
        self.assertEqual(Redactor().clean("plain words, nobody known"), "plain words, nobody known")

    def test_names_given_for_one_text(self):
        text = "The largest folder in your home is Ảnh cưới (12.0 GB)."
        self.assertEqual(self.redactor.clean(text, hide=[("Ảnh cưới", "[folder]")]),
                         "The largest folder in your home is [folder] (12.0 GB).")
        self.assertEqual(self.redactor.clean(text), text)

    def test_left_over(self):
        redactor = Redactor(BRIAN)
        self.assertEqual(redactor.left_over("nothing of anyone here"), [])
        self.assertEqual(redactor.left_over("but brianngo is"), ["brianngo"])
        self.assertEqual(redactor.left_over(redactor.clean("brianngo on ThinkPad-X280.lan, Brian Ngo")), [])
        # Everyday words are not counted, or every report would be suspect.
        self.assertEqual(Redactor(AN).left_over("an error at home"), [])


if __name__ == "__main__":
    unittest.main()
