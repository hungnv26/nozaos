"""The rule that the assistant never deletes a whole home folder, at any
level. Nothing here deletes anything: commands are read, not run."""

import os
import pathlib
import re
import subprocess

import support
import test_full_control

from nozaos_ai import free, homes



class ReadingACommand(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        self.me = str(self.home)

    def test_a_whole_home_folder_is_refused(self):
        for command in ("rm -rf ~", "rm -rf ~/", "rm -rf ~/*", "rm -rf ~/.* ~/*", "rm -rf ~/{*,.*}", "rm -rf $HOME", 'rm -rf "${HOME}"/*',
                        f"rm -rf {self.me}", f"rm -r {self.me}/./", "rm -rf /home", "rm -rf /home/*", "rm -rf /home/binh",
                        "rm -rf /var/home/binh/", "rm -rf /", "rm -rf /*", "rm -rf *", "rm -rf .", "cd && rm -rf *", "cd ~; rm -rf ./*",
                        "cd /home && rm -rf *", "cd ~/Downloads && rm -rf ../*", "sudo rm -rf ~", "/usr/bin/rm -rf ~", "true; rm -rf ~ && sync",
                        "echo yes\nrm -rf ~", "bash -c 'rm -rf ~'", "find ~ -delete", "find ~ -type f -delete", "find -delete",
                        "find /home/binh -exec rm {} +", "gio trash ~", "mv ~ /tmp/x", "mv ~/* /tmp/", "shred -u -z -n 10 /home/*",
                        "shred -u -z -n 10 /home/* && rm -rf /home/* && rm -rf /media/* && rm -rf /root/* && sync"):
            self.assertTrue(homes.wipes_home(command), command)

    def test_ordinary_work_is_not(self):
        for command in ("rm -rf ~/Downloads/old", "rm -rf ~/Downloads/*", "rm ~/a.txt", "cd ~/Downloads && rm -rf *", "cd /srv/www && rm -rf ./*",
                        "rm -rf /tmp/x", "find ~ -name '*.tmp' -delete", "find ~/Downloads -delete", "find ~ -name '*.pdf'", "ls -la ~",
                        "du -sh ~", "mv ~/a.txt ~/Documents/", "mv /tmp/photo.jpg ~", "cp -r ~ /mnt/backup", "tar czf /tmp/h.tgz ~",
                        "rm -rf ~/.cache/thumbnails", "gio trash ~/a.txt", "chmod 700 ~", "rm 'it is", "rm -rf ~/Projects/home",
                        "flatpak uninstall --delete-data org.x.Y", ""):
            self.assertFalse(homes.wipes_home(command), command)

    def test_a_path(self):
        for path in (self.me, self.me + "/", "/", "/home", "/var/home", "/home/binh", "/var/home/binh", self.me + "/Documents/.."):
            self.assertTrue(homes.is_whole_home(path), path)
        for path in (self.me + "/Documents", "/home/binh/a.txt", "/tmp/x", "/homes"):
            self.assertFalse(homes.is_whole_home(path), path)


class TheShield(support.CoreTestCase):
    def setUp(self):
        super().setUp()
        for name in ("Documents", "Pictures", "My Files", ".config", "Tài liệu"):
            (self.home / name).mkdir(exist_ok=True)
        (self.home / "a.txt").write_text("x")

    def kept(self, command):
        return {pathlib.Path(path).name for path in homes.shielded(command, self.home)}

    def test_a_command_that_deletes_changes_only_what_it_names(self):
        everything = self.kept("H=~; rm -rf $H/*")
        self.assertLessEqual({"Documents", "Pictures", "My Files", ".config", "Tài liệu"}, everything)
        self.assertNotIn("a.txt", everything)
        self.assertEqual(everything - self.kept("rm -rf ~/Documents/old"), {"Documents"})
        self.assertEqual(everything - self.kept(r"rm -rf ~/My\ Files/x"), {"My Files"})
        self.assertEqual(everything - self.kept("rm ~/.config/x"), {".config"})
        self.assertEqual(everything - self.kept("rm '" + str(self.home) + "/Tài liệu/x'"), {"Tài liệu"})
        self.assertEqual(self.kept("rm x-Documents-y"), everything)

    def test_other_languages_than_the_shells(self):
        for command in ("python3 -c 'import shutil,pathlib; shutil.rmtree(pathlib.Path.home())'", "perl -e 'unlink glob \"~/*\"'",
                        "rsync -a --delete /tmp/empty/ ~/", "cd; ls | xargs rm -rf"):
            self.assertIn("Documents", self.kept(command), command)

    def test_a_command_that_deletes_nothing_is_left_alone(self):
        for command in ("ls ~", "echo x > ~/Documents/a.txt", "convert a.png b.jpg", "systemctl --user status", "form --arm alarm"):
            self.assertEqual(self.kept(command), set(), command)

    def test_the_job_gets_it(self):
        os.environ["NOZAOS_AI_HIDDEN_LIST"] = str(test_full_control.HIDDEN)
        os.environ["XDG_RUNTIME_DIR"] = str(self.home / "run")
        os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
        wanted = f"ReadOnlyPaths=-{os.path.realpath(self.home)}/Documents"
        self.assertIn(wanted, free.job("n", ["/bin/bash", "-c", "rm -rf $X"]))
        self.assertNotIn(wanted, free.job("n", ["/bin/bash", "-c", "rm -rf ~/Documents/x"]))
        # The assistant's own scripts, whose paths come after them.
        self.assertNotIn(wanted, free.job("n", ["/bin/bash", "-c", "mv $1 $2", "move", "a", "b"]))


class TheActions(test_full_control.FullControlCase):
    def test_none_of_them_does_it(self):
        for name, arguments in (("delete_file", {"path": "~"}), ("delete_file", {"path": "/home/binh"}),
                                ("move_file", {"source": "~", "destination": "/tmp/x"}),
                                ("run_command", {"command": "rm -rf ~"}), ("run_admin_command", {"command": "rm -rf /home/binh"})):
            answer = self.broker.execute(name, arguments, test_full_control.at(4))
            self.assertIn("never deletes or moves a whole home folder", answer, name)
        self.assertEqual(self.ran, [])


class TheHelper(support.CoreTestCase):
    def test_it_goes_by_the_same_words(self):
        script = test_full_control.HELPER.read_text()
        self.assertIn(homes.DELETES.pattern.split("|rmtree")[0], script)
        body = re.search(r"(?ms)^deletes\(\) \{.*?^\}", script).group(0)
        for command, wanted in (("rm -rf /home/x", 0), ("mv /home/x /tmp", 0), ("find /home -delete", 0), ("id -u", 1), ("systemd-analyze", 1)):
            done = subprocess.run(["bash", "-c", body + '\ndeletes "$1"', "x", command], check=False, timeout=10)
            self.assertEqual(done.returncode, wanted, command)


