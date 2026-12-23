"""Finding Windows drives, with a made-up system in place of the real one."""

import json
import os
import subprocess
import unittest
from unittest import mock

import support
from nozaos_import import drives


class FakeSystem:
    """Stands in for drives.System: `mounted` and `blocks` are what the
    system has, `on_mount` says what mounting each device does (a folder to
    "mount" it at, or a MountError)."""

    def __init__(self, mounted=(), blocks=(), on_mount=None):
        self.mounted = list(mounted)
        self.blocks = [dict({"fstype": "", "label": "", "size": 0, "mountpoint": "", "children": 0}, **block)
                       for block in blocks]
        self.on_mount = on_mount or {}
        self.mount_calls, self.unmount_calls = [], []

    def mounts(self):
        return list(self.mounted)

    def block_devices(self):
        return list(self.blocks)

    def mount(self, device):
        self.mount_calls.append(device)
        answer = self.on_mount[device]
        if isinstance(answer, Exception):
            raise answer
        return str(answer)

    def unmount(self, device):
        self.unmount_calls.append(device)


class WindowsOrNotTest(support.ImportTestCase):
    def test_a_drive_with_users_and_windows_is_one(self):
        self.assertTrue(drives.is_windows(self.windows()))

    def test_capitals_do_not_matter(self):
        (self.drive / "USERS").mkdir(parents=True)
        (self.drive / "windows").mkdir()
        self.assertTrue(drives.is_windows(self.drive))
        self.assertEqual(drives.child(self.drive, "Users"), str(self.drive / "USERS"))

    def test_a_drive_with_only_one_of_them_is_not(self):
        (self.drive / "Users").mkdir(parents=True)
        self.assertFalse(drives.is_windows(self.drive))
        self.assertFalse(drives.is_windows(self.folder / "not-there"))

    def test_a_link_named_windows_does_not_count(self):
        (self.drive / "Users").mkdir(parents=True)
        (self.folder / "elsewhere").mkdir()
        os.symlink(self.folder / "elsewhere", self.drive / "Windows")
        self.assertFalse(drives.is_windows(self.drive))

    def test_a_folder_given_by_name(self):
        self.windows()
        drive = drives.folder_drive(str(self.drive))
        self.assertEqual((drive.state, drive.mount_point, drive.device), (drives.READY, str(self.drive), ""))
        self.assertIsNone(drives.folder_drive(str(self.home)))


class FindDrivesTest(support.ImportTestCase):
    def test_a_mounted_windows_drive_is_found_and_left_mounted(self):
        self.windows()
        system = FakeSystem(
            mounted=[("/dev/sda2", "/", False), ("/dev/sdb2", str(self.drive), False), ("/dev/sdb2", str(self.drive), False)],
            blocks=[{"name": "/dev/sdb2", "fstype": "ntfs", "label": "Acer", "size": 256 * 1024**3,
                     "mountpoint": str(self.drive)}])
        found = drives.find_drives(system)
        self.assertEqual(len(found), 1)
        drive = found[0]
        self.assertEqual((drive.state, drive.device, drive.label, drive.read_only, drive.mounted_here),
                         (drives.READY, "/dev/sdb2", "Acer", False, False))
        self.assertEqual(drive.name(), "Acer (256 GB)")
        self.assertEqual(drive.problem(), "")
        drives.release(found, system)
        self.assertEqual((system.mount_calls, system.unmount_calls), ([], []))

    def test_an_unmounted_windows_partition_is_mounted_and_released(self):
        self.windows()
        system = FakeSystem(blocks=[{"name": "/dev/sdb2", "fstype": "ntfs", "size": 5 * 1024**3}],
                            on_mount={"/dev/sdb2": self.drive})
        found = drives.find_drives(system)
        self.assertEqual([(d.state, d.mount_point, d.read_only, d.mounted_here) for d in found],
                         [(drives.READY, str(self.drive), True, True)])
        self.assertEqual(found[0].name(), "Windows drive (5.0 GB)")
        drives.release(found, system)
        drives.release(found, system)  # a second time does nothing
        self.assertEqual(system.unmount_calls, ["/dev/sdb2"])

    def test_an_ntfs_partition_without_windows_is_unmounted_again(self):
        data = self.folder / "data"
        (data / "Films").mkdir(parents=True)
        system = FakeSystem(blocks=[{"name": "/dev/sdc1", "fstype": "ntfs"}], on_mount={"/dev/sdc1": data})
        self.assertEqual(drives.find_drives(system), [])
        self.assertEqual(system.unmount_calls, ["/dev/sdc1"])

    def test_other_file_systems_are_not_mounted(self):
        system = FakeSystem(blocks=[{"name": "/dev/sda1", "fstype": "vfat"}, {"name": "/dev/sda2", "fstype": "btrfs"},
                                    {"name": "/dev/sda", "children": 2}])
        self.assertEqual(drives.find_drives(system), [])
        self.assertEqual(system.mount_calls, [])

    def test_a_bitlocker_partition_is_reported_as_locked(self):
        system = FakeSystem(blocks=[{"name": "/dev/nvme0n1p3", "fstype": "BitLocker", "size": 100 * 1024**3}])
        found = drives.find_drives(system)
        self.assertEqual([d.state for d in found], [drives.LOCKED])
        self.assertIn("locked", found[0].problem())
        self.assertIn("Files", found[0].problem())
        self.assertEqual(system.mount_calls, [])

    def test_an_unlocked_bitlocker_partition_is_used_through_what_is_below_it(self):
        self.windows()
        system = FakeSystem(
            blocks=[{"name": "/dev/sdb2", "fstype": "BitLocker", "children": 1},
                    {"name": "/dev/mapper/bitlk-1", "fstype": "ntfs"}],
            on_mount={"/dev/mapper/bitlk-1": self.drive})
        found = drives.find_drives(system)
        self.assertEqual([(d.state, d.device) for d in found], [(drives.READY, "/dev/mapper/bitlk-1")])

    def test_a_hibernated_drive_is_explained(self):
        said = ("Error mounting /dev/sdb2: GDBus.Error:org.freedesktop.UDisks2.Error.Failed: Error mounting "
                "/dev/sdb2 at /run/media/an/Acer: wrong fs type, bad option, bad superblock on /dev/sdb2")
        system = FakeSystem(blocks=[{"name": "/dev/sdb2", "fstype": "ntfs", "label": "Acer"}],
                            on_mount={"/dev/sdb2": drives.MountError(drives.mount_failure(said), said)})
        found = drives.find_drives(system)
        self.assertEqual([(d.state, d.reason, d.detail) for d in found], [(drives.FAILED, drives.HIBERNATED, said)])
        self.assertIn("not shut down fully", found[0].problem())
        self.assertEqual(found[0].as_dict()["state"], "failed")

    def test_a_drive_that_would_need_a_password_is_explained(self):
        system = FakeSystem(blocks=[{"name": "/dev/sda3", "fstype": "ntfs"}],
                            on_mount={"/dev/sda3": drives.MountError(drives.REFUSED, "Not authorized")})
        found = drives.find_drives(system)
        self.assertEqual(found[0].reason, drives.REFUSED)
        self.assertIn("Open Files", found[0].problem())

    def test_ready_drives_come_first(self):
        self.windows()
        system = FakeSystem(blocks=[{"name": "/dev/sda3", "fstype": "BitLocker"}, {"name": "/dev/sdb2", "fstype": "ntfs"}],
                            on_mount={"/dev/sdb2": self.drive})
        self.assertEqual([d.state for d in drives.find_drives(system)], [drives.READY, drives.LOCKED])

    def test_without_mounting(self):
        system = FakeSystem(blocks=[{"name": "/dev/sdb2", "fstype": "ntfs"}])
        found = drives.find_drives(system, mount=False)
        self.assertEqual([d.state for d in found], [drives.CLOSED])
        self.assertEqual(system.mount_calls, [])


class SystemTest(unittest.TestCase):
    def test_why_a_mount_failed(self):
        self.assertEqual(drives.mount_failure("GDBus.Error:org.freedesktop.UDisks2.Error.NotAuthorizedCanObtain: "
                                              "Not authorized to perform operation"), drives.REFUSED)
        self.assertEqual(drives.mount_failure("Windows is hibernated, refused to mount."), drives.HIBERNATED)
        self.assertEqual(drives.mount_failure("The disk contains an unclean file system (0, 0)."), drives.HIBERNATED)
        self.assertEqual(drives.mount_failure("Object does not exist at path"), drives.OTHER)

    def test_spaces_in_mount_points(self):
        self.assertEqual(drives.unescape("/run/media/an/My\\040Drive"), "/run/media/an/My Drive")

    def test_partitions_from_lsblk(self):
        tree = {"blockdevices": [
            {"name": "/dev/sda", "fstype": None, "label": None, "size": 512110190592, "mountpoint": None, "uuid": None,
             "children": [
                 {"name": "/dev/sda1", "fstype": "vfat", "label": None, "size": "104857600", "mountpoint": "/boot/efi"},
                 {"name": "sda3", "fstype": "ntfs", "label": "Acer", "size": 511000000000, "mountpoint": None},
             ]}]}
        done = subprocess.CompletedProcess([], 0, stdout=json.dumps(tree), stderr="")
        with mock.patch("subprocess.run", return_value=done) as run:
            blocks = drives.System().block_devices()
        self.assertEqual(run.call_args.args[0][:2], ["lsblk", "--json"])
        self.assertEqual([(b["name"], b["fstype"], b["label"], b["size"], b["mountpoint"], b["children"]) for b in blocks],
                         [("/dev/sda", "", "", 512110190592, "", 2), ("/dev/sda1", "vfat", "", 104857600, "/boot/efi", 0),
                          ("/dev/sda3", "ntfs", "Acer", 511000000000, "", 0)])

    def test_no_lsblk_is_no_partitions(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("lsblk")):
            self.assertEqual(drives.System().block_devices(), [])

    def test_mounting_is_read_only_and_never_asks(self):
        done = subprocess.CompletedProcess([], 0, stdout="Mounted /dev/sdb2 at /tmp\n", stderr="")
        with mock.patch("subprocess.run", return_value=done) as run, \
                mock.patch.object(drives.System, "mounts", return_value=[]):
            where = drives.System().mount("/dev/sdb2")
        self.assertEqual(where, "/tmp")
        command = run.call_args.args[0]
        self.assertEqual(command[:2], ["udisksctl", "mount"])
        self.assertEqual(command[command.index("--options") + 1], "ro")
        self.assertIn("--no-user-interaction", command)

    def test_a_refused_mount(self):
        done = subprocess.CompletedProcess([], 1, stdout="", stderr="Error mounting /dev/sda3: GDBus.Error:"
                                           "org.freedesktop.UDisks2.Error.NotAuthorizedCanObtain: Not authorized")
        with mock.patch("subprocess.run", return_value=done), self.assertRaises(drives.MountError) as raised:
            drives.System().mount("/dev/sda3")
        self.assertEqual(raised.exception.reason, drives.REFUSED)

    def test_no_udisks(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("udisksctl")), \
                self.assertRaises(drives.MountError) as raised:
            drives.System().mount("/dev/sda3")
        self.assertEqual(raised.exception.reason, drives.OTHER)


if __name__ == "__main__":
    unittest.main()
