"""Finding Windows drives.

A Windows drive is a file system with a Users folder and a Windows folder at
its top, in any mix of capitals. This looks at the file systems that are
mounted already and at NTFS partitions that are not; those it mounts through
udisks, read-only and without ever asking for a password, and it unmounts
again whatever it mounted (release()).

Nothing here writes to a drive. A drive that was already mounted for writing
(by clicking it in Files, say) is left mounted as it is; the rest of this
program only opens files on it for reading.

The part that talks to the system is the class System, so that the tests can
put a made-up system in its place.
"""

import json
import os
import re
import subprocess

from .i18n import _, size_text

READY = "ready"  # mounted, and it is a Windows drive
LOCKED = "locked"  # BitLocker: the person has to unlock it in Files
FAILED = "failed"  # NTFS, and it could not be mounted
CLOSED = "closed"  # NTFS, not mounted, and mounting was not asked for

# Why a mount failed.
HIBERNATED = "hibernated"
REFUSED = "refused"
OTHER = "other"


class MountError(Exception):
    def __init__(self, reason, detail=""):
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail


def child(folder, name):
    """The path of `name` inside `folder`, found without regard to capitals
    ("users", "USERS"), or None. Linux reads a Windows drive with capitals
    mattering; Windows wrote it with capitals not mattering."""
    exact = os.path.join(folder, name)
    if os.path.lexists(exact):
        return exact
    wanted = name.casefold()
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.name.casefold() == wanted:
                    return entry.path
    except OSError:
        pass
    return None


def real_folder(path):
    """True for a folder that is not a link to one."""
    return path is not None and os.path.isdir(path) and not os.path.islink(path)


def is_windows(folder):
    return real_folder(child(folder, "Users")) and real_folder(child(folder, "Windows"))


class Drive:
    def __init__(self, device="", label="", size=0, mount_point="", state=READY, reason="", detail="",
                 read_only=False, mounted_here=False):
        self.device = device  # "/dev/sdb2"; empty for a plain folder
        self.label = label
        self.size = size  # bytes; 0 when not known
        self.mount_point = mount_point
        self.state = state
        self.reason = reason  # for FAILED: HIBERNATED, REFUSED or OTHER
        self.detail = detail  # what the system said, for the log
        self.read_only = read_only
        self.mounted_here = mounted_here  # mounted by this program, to be unmounted by it

    def name(self):
        """What the drive is called in a list: "Acer (238 GB)"."""
        label = self.label or _("Windows drive")
        return _("{label} ({size})").format(label=label, size=size_text(self.size)) if self.size else label

    def problem(self):
        """Why the drive cannot be used and what to do, in plain words; empty
        for a drive that is ready."""
        if self.state == LOCKED:
            return _("This drive is locked (BitLocker). Open Files, click the drive and type its password or "
                     "recovery key there. Then start this again.")
        if self.state == CLOSED:
            return _("This drive has not been opened yet.")
        if self.state == FAILED and self.reason == HIBERNATED:
            return _("This drive could not be opened, most likely because Windows on it was not shut down fully. "
                     "Start Windows, hold the Shift key while you choose Shut down, and then try again.")
        if self.state == FAILED and self.reason == REFUSED:
            return _("NozaOS did not open this drive by itself, because that would need a password. Open Files, "
                     "click the drive there, and then start this again.")
        if self.state == FAILED:
            return _("This drive could not be opened. Open Files and click the drive there to see what is wrong "
                     "with it.")
        return ""

    def as_dict(self):
        return {
            "device": self.device,
            "label": self.label,
            "name": self.name(),
            "size": self.size,
            "mount_point": self.mount_point,
            "state": self.state,
            "read_only": self.read_only,
            "problem": self.problem(),
            "detail": self.detail,
        }


def unescape(text):
    """A field of /proc/mounts as it is: a space is written \\040 there."""
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match.group(1), 8)), text)


def mount_failure(text):
    """Why udisks could not mount, from what it said."""
    lowered = text.lower()
    if "notauthorized" in lowered or "not authorized" in lowered:
        return REFUSED
    # ntfs-3g says "hibernated" or "unclean file system"; the kernel's own
    # NTFS driver only gets "wrong fs type" through to us and writes the real
    # reason ("volume is dirty") into the kernel log.
    for sign in ("hibernat", "unclean", "dirty", "unsafe state", "wrong fs type", "windows cache"):
        if sign in lowered:
            return HIBERNATED
    return OTHER


class System:
    """The running system: what is mounted, which partitions exist, and
    mounting through udisks."""

    MOUNTS = "/proc/self/mounts"

    def mounts(self):
        """[(device, mount point, read-only?)] of what is mounted from a
        device."""
        found = []
        try:
            with open(self.MOUNTS, encoding="utf-8", errors="surrogateescape") as lines:
                for line in lines:
                    fields = line.split()
                    if len(fields) >= 4 and fields[0].startswith("/dev/"):
                        found.append((unescape(fields[0]), unescape(fields[1]), "ro" in fields[3].split(",")))
        except OSError:
            pass
        return found

    def block_devices(self):
        """Every disk and partition as lsblk gives them, without the nesting:
        [{"name": "/dev/sdb2", "fstype", "label", "size", "mountpoint",
        "children": how many}]."""
        try:
            done = subprocess.run(
                ["lsblk", "--json", "--bytes", "--paths", "-o", "NAME,FSTYPE,LABEL,SIZE,MOUNTPOINT,UUID"],
                capture_output=True, text=True, timeout=60)
            tree = json.loads(done.stdout).get("blockdevices", [])
        except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
            return []
        flat = []

        def walk(nodes):
            for node in nodes:
                if not isinstance(node, dict) or not node.get("name"):
                    continue
                children = node.get("children") or []
                name = str(node["name"])
                try:
                    size = int(node.get("size") or 0)
                except (TypeError, ValueError):
                    size = 0
                flat.append({
                    "name": name if name.startswith("/") else "/dev/" + name,
                    "fstype": node.get("fstype") or "",
                    "label": node.get("label") or "",
                    "size": size,
                    "mountpoint": node.get("mountpoint") or "",
                    "children": len(children),
                })
                walk(children)

        walk(tree)
        return flat

    def mount(self, device):
        """Mounts a partition read-only and returns where. Never asks for a
        password: a drive that needs one fails with REFUSED."""
        try:
            done = subprocess.run(
                ["udisksctl", "mount", "--block-device", device, "--options", "ro", "--no-user-interaction"],
                capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as error:
            raise MountError(OTHER, str(error)) from error
        said = (done.stdout + done.stderr).strip()
        if done.returncode != 0 and "alreadymounted" not in said.lower():
            raise MountError(mount_failure(said), said)
        where = self.mounted_at(device)
        if not where:
            # "Mounted /dev/sdb2 at /run/media/an/Windows"
            match = re.search(r" at [`']?(/.+?)[.']?\s*$", said)
            where = match.group(1) if match else ""
        if not where or not os.path.isdir(where):
            raise MountError(OTHER, said)
        return where

    def mounted_at(self, device):
        wanted = os.path.realpath(device)
        for mounted, where, _read_only in self.mounts():
            if os.path.realpath(mounted) == wanted:
                return where
        return ""

    def unmount(self, device):
        try:
            subprocess.run(["udisksctl", "unmount", "--block-device", device, "--no-user-interaction"],
                           capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            pass


def find_drives(system=None, mount=True):
    """The Windows drives of this PC, the ready ones first, then the ones
    that need something from the person (locked, could not be opened).

    With mount=False nothing is mounted: an NTFS partition that is not
    mounted comes back as CLOSED, whether Windows is on it or not.
    """
    system = system or System()
    blocks = system.block_devices()
    by_device = {os.path.realpath(block["name"]): block for block in blocks}
    ready, others, seen = [], [], set()

    for device, where, read_only in system.mounts():
        key = os.path.realpath(device)
        if key in seen or not is_windows(where):
            continue
        seen.add(key)
        block = by_device.get(key, {})
        ready.append(Drive(device=device, label=block.get("label", ""), size=block.get("size", 0),
                           mount_point=where, read_only=read_only))
    mounted = {os.path.realpath(device) for device, _where, _read_only in system.mounts()}

    for block in blocks:
        key = os.path.realpath(block["name"])
        kind = block["fstype"].lower()
        if key in seen or key in mounted or block["mountpoint"]:
            continue
        described = {"device": block["name"], "label": block["label"], "size": block["size"]}
        if kind == "bitlocker":
            # Unlocked in Files, it has the opened file system below it, and
            # that one is looked at like any other partition.
            if not block["children"]:
                others.append(Drive(state=LOCKED, **described))
        elif kind in ("ntfs", "ntfs3"):
            if not mount:
                others.append(Drive(state=CLOSED, **described))
                continue
            try:
                where = system.mount(block["name"])
            except MountError as error:
                others.append(Drive(state=FAILED, reason=error.reason, detail=error.detail, **described))
                continue
            if is_windows(where):
                seen.add(key)
                ready.append(Drive(mount_point=where, read_only=True, mounted_here=True, **described))
            else:
                system.unmount(block["name"])  # an NTFS partition with something else on it
    return ready + others


def folder_drive(folder):
    """A folder that holds a copy of a Windows drive (Users and Windows at
    its top), as a drive. None when it is not one."""
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder) or not is_windows(folder):
        return None
    return Drive(label=os.path.basename(folder.rstrip("/")) or folder, mount_point=folder)


def release(drives, system=None):
    """Unmounts what find_drives() mounted. A drive that is in use (open in
    Files, say) stays mounted; that does no harm, it is read-only."""
    system = system or System()
    for drive in drives:
        if drive.mounted_here and drive.device:
            system.unmount(drive.device)
            drive.mounted_here = False
