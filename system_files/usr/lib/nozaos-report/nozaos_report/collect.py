"""Gathers what a problem report holds. Nothing here sends anything.

Everything is read through one object, System, so that tests can put a
made-up PC in its place. What is read, and nothing else:

    the NozaOS version, the day the image was built, its name, standard or
    Nvidia; the PC's maker and model; processor; memory size; the graphics
    driver in use; the desktop's language; the findings of the five PC
    check-ups; warnings and errors of this start-up from the journal (at
    most 200 lines of the session's, 200 of the system's when this account
    may read them); the services that failed.

Never read: the machine id, the serial numbers and UUID of the PC and its
disks, the list of files, anything in the home folder.

Read only to be taken OUT of the report (redact.py): the account name, the
real name, the home folder, the PC's name, the names of Wi-Fi networks.

The check-ups are the assistant's (nozaos_ai.checkups). The network one is
run without its two probes, the name look-up and the ping of the router, so
that making a report opens no network connection at all; it then says what
NetworkManager already knows.
"""

import contextlib
import glob
import json
import os
import pathlib
import pwd
import re
import socket
import subprocess
import sys
import time

from .redact import FOLDER, NETWORK, Identity

JOURNAL_LINES = 200
CHECKUPS = ("slow_pc", "wifi", "disk", "crashes", "updates")
NO_MODEL_NAME = frozenset((
    "", "none", "not specified", "not applicable", "system version", "default string", "to be filled by o.e.m.",
    "system product name", "unknown", "n/a",
))


class System:
    """The PC as the collector sees it. Tests replace this."""

    def run(self, command, timeout=10):
        """A command's output, or "" when it is missing or fails to start."""
        environment = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
        environment.pop("LANGUAGE", None)
        try:
            done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout,
                                  check=False, env=environment, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as late:
            partial = late.stdout or ""
            return partial.decode("utf-8", "replace") if isinstance(partial, bytes) else partial
        except (OSError, subprocess.SubprocessError):
            return ""
        return done.stdout

    def read(self, path):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                return handle.read()
        except OSError:
            return ""

    def environ(self, name):
        return os.environ.get(name, "")

    def graphics_drivers(self):
        """The kernel drivers behind the graphics cards: "i915", "nvidia"."""
        found = set()
        for link in glob.glob("/sys/class/drm/card[0-9]*/device/driver"):
            with contextlib.suppress(OSError):
                found.add(os.path.basename(os.readlink(link)))
        return sorted(found)

    def account(self):
        """(account name, real name, [home folder as it is written])."""
        try:
            entry = pwd.getpwuid(os.getuid())
        except KeyError:
            return os.environ.get("USER", ""), "", [os.path.expanduser("~")]
        homes = {entry.pw_dir, os.path.realpath(entry.pw_dir), os.environ.get("HOME", "")}
        return entry.pw_name, entry.pw_gecos.split(",")[0], sorted(home for home in homes if home)

    def host_name(self):
        return socket.gethostname()  # asks the kernel, not the network

    def checkups(self):
        """The findings of the five check-ups: [{"text", "hide"}], or None
        when the assistant's check-ups are not on this PC. "hide" lists
        names a check-up put into its text, with what to show instead."""
        ai = pathlib.Path(__file__).resolve().parent.parent.parent / "nozaos-ai"
        if ai.is_dir() and str(ai) not in sys.path:
            sys.path.append(str(ai))
        try:
            from nozaos_ai import checkups
        except Exception:  # not installed, or broken: a report is still worth making
            return None
        return run_checkups(checkups)


@contextlib.contextmanager
def no_probes(checkups):
    """Runs the network check-up without its look-up of a name and its ping.

    Yields False when the check-ups module has changed so that this cannot
    be done; the network check-up is then left out instead of run as it is.
    """
    if not (callable(getattr(checkups, "names_resolve", None)) and callable(getattr(checkups, "succeeds", None))):
        yield False
        return
    names_resolve, succeeds = checkups.names_resolve, checkups.succeeds
    # "Cannot be run": the check-up then says nothing about the router.
    checkups.succeeds = lambda command, timeout=10: None
    # Leaves the verdict to what NetworkManager reports.
    checkups.names_resolve = lambda *arguments, **named: True
    try:
        yield True
    finally:
        checkups.names_resolve, checkups.succeeds = names_resolve, succeeds


def run_checkups(checkups):
    results = []
    with no_probes(checkups) as quiet:
        for name in CHECKUPS:
            if name == "wifi" and not quiet:
                continue
            try:
                result = checkups.run_checkup(name)
                text = checkups.as_text(result)
            except Exception:  # one broken check-up must not cost the report
                continue
            facts = result.get("facts", {}) if isinstance(result, dict) else {}
            hide = [(entry.get("folder", ""), FOLDER) for entry in facts.get("largest_folders_in_home", [])
                    if isinstance(entry, dict)]
            hide += [(entry.get("network", ""), NETWORK) for entry in facts.get("adapters", [])
                     if isinstance(entry, dict)]
            results.append({"text": text, "hide": [pair for pair in hide if pair[0]]})
    return results


def os_release(text):
    values = {}
    for line in text.splitlines():
        name, equals, value = line.partition("=")
        if equals and not name.startswith("#"):
            values[name.strip()] = value.strip().strip('"').strip("'")
    return values


def image_name(reference):
    """"ostree-image-signed:docker://ghcr.io/someone/nozaos:latest" as
    "nozaos:latest": whose registry it came from is not the report's business."""
    return reference.rsplit("/", 1)[-1].strip() if reference else ""


def iso_time(value):
    """A build time as "2026-12-23T04:11:22Z", from bootc's text or
    rpm-ostree's seconds. "" when it is neither."""
    if isinstance(value, (int, float)) and value > 0:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(value))
    if isinstance(value, str) and re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", value):
        return value[:19] + "Z"
    return ""


def booted_image(system):
    """{"image", "built"} of the system in use, as far as this account may
    know. bootc first; it wants an administrator on most systems, so
    rpm-ostree, which answers anyone, is asked next."""
    with contextlib.suppress(ValueError, AttributeError, TypeError):
        status = json.loads(system.run(["bootc", "status", "--json"], timeout=15) or "{}")
        image = ((status.get("status") or {}).get("booted") or {}).get("image") or {}
        name = image_name((image.get("image") or {}).get("image", ""))
        if name:
            return {"image": name, "built": iso_time(image.get("timestamp"))}
    with contextlib.suppress(ValueError, AttributeError, TypeError):
        status = json.loads(system.run(["rpm-ostree", "status", "--json"], timeout=20) or "{}")
        for deployment in status.get("deployments", []):
            if deployment.get("booted"):
                reference = deployment.get("container-image-reference") or deployment.get("origin") or ""
                return {"image": image_name(reference), "built": iso_time(deployment.get("timestamp"))}
    return {"image": "", "built": ""}


def version(system):
    """What says which NozaOS this is. No part of it differs between two
    PCs that run the same image."""
    release = os_release(system.read("/etc/os-release") or system.read("/usr/lib/os-release"))
    booted = booted_image(system)
    variant = system.read("/usr/share/nozaos/variant").strip().lower()
    if variant not in ("standard", "nvidia"):
        variant = "nvidia" if "nvidia" in booted["image"].lower() else "standard"
    return {
        "name": release.get("PRETTY_NAME", "") or release.get("NAME", ""),
        "version": release.get("IMAGE_VERSION", "") or release.get("VERSION_ID", ""),
        "detail": release.get("VERSION", ""),
        "image": booted["image"],
        "built": booted["built"],
        "variant": variant,
    }


def model(system):
    maker = system.read("/sys/class/dmi/id/sys_vendor").strip()
    product = system.read("/sys/class/dmi/id/product_name").strip()
    # Some makers (Lenovo) put the name people know, "ThinkPad X280", here.
    known_as = system.read("/sys/class/dmi/id/product_version").strip()
    parts = [part for part in (maker, product) if part.lower() not in NO_MODEL_NAME]
    text = " ".join(parts)
    if known_as.lower() not in NO_MODEL_NAME and known_as not in text:
        text = f"{text} ({known_as})" if text else known_as
    return text


def processor(system):
    for line in system.read("/proc/cpuinfo").splitlines():
        name, colon, value = line.partition(":")
        if colon and name.strip() in ("model name", "Model", "Hardware"):
            return " ".join(value.split())
    return ""


def memory(system):
    for line in system.read("/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            with contextlib.suppress(ValueError, IndexError):
                return f"{round(int(line.split()[1]) / 1024 ** 2)} GB"
    return ""


def journal(system, whose):
    """The last warnings and errors of this start-up. `whose` is "--user"
    or "--system". Without the PC's name on every line."""
    printed = system.run(["journalctl", "-b", "-p", "4", whose, "-q", "--no-hostname", "--no-pager",
                          "-o", "short", "-n", str(JOURNAL_LINES)], timeout=20)
    lines = [line.rstrip() for line in printed.splitlines() if line.strip() and not line.startswith("-- ")]
    return [line for line in lines if not personal(line)][-JOURNAL_LINES:]


# Programs whose log lines name the person's own files: rclone, which shows
# a cloud drive as a folder (the units nozaos-cloud@NAME), writes the name of
# the file it could not fetch or send. Such lines are left out whole.
PERSONAL_SOURCES = re.compile(r"^\S+ +\d+ +[\d:]+ +(rclone|nozaos-cloud\S*)\[\d+\]:|nozaos-cloud@")


def personal(line):
    return bool(PERSONAL_SOURCES.search(line))


def failed_units(system, whose):
    printed = system.run(["systemctl", whose, "--failed", "--plain", "--no-legend", "--no-pager"])
    units = []
    for line in printed.splitlines():
        words = line.replace("●", " ").split()
        if words:
            units.append(words[0])
    return units


def nmcli_names(printed):
    """The values of a one-column `nmcli -t` listing; a colon in a value
    is written "\\:" there."""
    return [line.replace("\\:", ":").replace("\\\\", "\\") for line in printed.splitlines() if line.strip()]


def identity(system):
    """Who and where this PC is, for taking exactly that out."""
    user, real_name, homes = system.account()
    networks = nmcli_names(system.run(["nmcli", "-t", "-f", "NAME", "connection", "show"]))
    # The networks in the air around the PC, from the list it already has
    # (no new scan): the one in use, and the neighbours' that logs mention.
    networks += nmcli_names(system.run(["nmcli", "-t", "-f", "SSID", "device", "wifi", "list", "--rescan", "no"]))
    host = system.host_name() or system.read("/etc/hostname").strip()
    return Identity(user=user, real_name=real_name, homes=homes, host=host, networks=networks)


def collect(description="", system=None):
    """Everything a report is made of, not yet cleaned: (facts, identity)."""
    system = system or System()
    language = system.environ("LANGUAGE") or system.environ("LC_ALL") or system.environ("LC_MESSAGES") \
        or system.environ("LANG")
    facts = {
        "description": description or "",
        "version": version(system),
        "model": model(system),
        "processor": processor(system),
        "memory": memory(system),
        "graphics": system.graphics_drivers(),
        "language": language,
        "checkups": system.checkups(),
        "failed": {"session": failed_units(system, "--user"), "system": failed_units(system, "--system")},
        "journal": {"session": journal(system, "--user"), "system": journal(system, "--system")},
    }
    return facts, identity(system)
