"""PC check-ups: fixed look-ups written as ordinary code.

Each one reads a known set of facts and turns them into findings in plain
words. They need no model. When a model is connected, the assistant can be
given the same facts to explain them, but only after the user has agreed to
that (the "share_checkups" setting).

Nothing here changes the system.
"""

import json
import os
import shutil
import re
import socket
import subprocess
import threading
import time

from .i18n import _, ngettext

OK, NOTE, PROBLEM = "ok", "note", "problem"


def run(command, timeout=10):
    """Runs a command, returns its output, or "" when it is missing.

    A command stopped for taking too long gives what it had printed so far.
    """
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as late:
        partial = late.stdout or ""
        return partial.decode("utf-8", "replace") if isinstance(partial, bytes) else partial
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout


def succeeds(command, timeout=10):
    """True or False as the command ends well or not; None when it cannot be run."""
    try:
        done = subprocess.run(command, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return False
    except (OSError, subprocess.SubprocessError):
        return None
    return done.returncode == 0


def nmcli_fields(line, count):
    """Splits one line of nmcli's terse output into at most `count` fields.

    nmcli separates fields with colons and writes a colon inside a value as
    a backslash followed by the colon; that is put back here.
    """
    fields = re.split(r"(?<!\\):", line, maxsplit=count - 1)
    return [field.replace("\\:", ":").replace("\\\\", "\\") for field in fields]


def names_resolve(name="fedoraproject.org", seconds=4):
    """Whether a name can be looked up, giving up after a few seconds.

    Looking a name up has no time limit of its own, so it runs on the side.
    """
    answer = []

    def look_up():
        try:
            socket.getaddrinfo(name, 443)
            answer.append(True)
        except OSError:
            answer.append(False)

    thread = threading.Thread(target=look_up, daemon=True)
    thread.start()
    thread.join(seconds)
    return bool(answer and answer[0])


def crashed(program, count):
    """The sentence that says how often a program crashed."""
    if count == 2:
        return _("{program} crashed twice in the last week.").format(program=program)
    return ngettext(
        "{program} crashed once in the last week.", "{program} crashed {n} times in the last week.", count
    ).format(program=program, n=count)


def finding(level, text, advice=""):
    return {"level": level, "text": text, "advice": advice}


def gigabytes(number_of_bytes):
    return f"{number_of_bytes / 1024 ** 3:.1f} GB"


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def busiest_programs(seconds=1.0, count=5):
    """Which programs use the processor right now, measured over a moment.

    `ps` only gives an average since each program started, which says
    nothing about what is busy now, so the counters in /proc are read twice.
    Returns [{"program", "processor_percent"}], where 100 is one whole core.
    """
    ticks = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100

    def sample():
        used = {}
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            stat = read(f"/proc/{entry}/stat")
            # The name is in brackets and may itself hold spaces or brackets.
            start, end = stat.find("("), stat.rfind(")")
            fields = stat[end + 2:].split()
            if start < 0 or len(fields) < 13:
                continue
            used[entry] = (stat[start + 1:end], int(fields[11]) + int(fields[12]))
        return used

    try:
        before = sample()
        time.sleep(seconds)
        after = sample()
    except OSError:
        return []
    mine = str(os.getpid())
    busy = []
    for pid, (name, total) in after.items():
        if pid in before and pid != mine:
            percent = (total - before[pid][1]) * 100 / ticks / seconds
            if percent >= 1:
                busy.append({"program": name, "processor_percent": round(percent)})
    busy.sort(key=lambda entry: entry["processor_percent"], reverse=True)
    return busy[:count]


# -- slow PC ----------------------------------------------------------------
def slow_pc():
    facts, findings = {}, []
    cores = os.cpu_count() or 1
    load = read("/proc/loadavg").split()
    facts["processor_cores"] = cores
    if load:
        facts["load_last_minute"] = float(load[0])
        facts["load_last_15_minutes"] = float(load[2])

    memory = {}
    for line in read("/proc/meminfo").splitlines():
        name, _colon, rest = line.partition(":")
        if rest.strip().endswith("kB"):
            memory[name] = int(rest.split()[0]) * 1024
    total, available = memory.get("MemTotal", 0), memory.get("MemAvailable", 0)
    swap_total, swap_free = memory.get("SwapTotal", 0), memory.get("SwapFree", 0)
    facts["memory_total"] = gigabytes(total)
    facts["memory_free_for_apps"] = gigabytes(available)
    facts["swap_in_use"] = gigabytes(swap_total - swap_free)

    busy = busiest_programs()
    hungry = []
    for line in run(["ps", "-eo", "pmem,comm", "--sort=-pmem", "--no-headers"]).splitlines()[:5]:
        parts = line.split(None, 1)
        if len(parts) == 2:
            hungry.append({"program": parts[1], "memory_percent": float(parts[0])})
    facts["busiest_programs"] = busy
    facts["programs_using_most_memory"] = hungry
    uptime = read("/proc/uptime").split()
    if uptime:
        facts["days_since_restart"] = round(float(uptime[0]) / 86400, 1)

    if total and available / total < 0.10:
        names = ", ".join(entry["program"] for entry in hungry[:3])
        findings.append(finding(
            PROBLEM,
            _("Memory is almost full: {free} of {total} is free.").format(free=gigabytes(available), total=gigabytes(total)),
            _("Close programs you are not using. The largest now: {names}.").format(names=names)))
    elif total and available / total < 0.25:
        findings.append(finding(
            NOTE, _("Memory is getting tight: {free} of {total} is free.").format(free=gigabytes(available), total=gigabytes(total))))
    if swap_total and (swap_total - swap_free) / swap_total > 0.5:
        findings.append(finding(
            NOTE, _("The PC is using a lot of swap, which is slower than real memory."),
            _("Closing large programs or restarting the PC frees it.")))
    for entry in busy:
        if entry["processor_percent"] >= 80:
            findings.append(finding(
                NOTE,
                _("{program} is keeping the processor busy ({percent}%).").format(
                    program=entry["program"], percent=f"{entry['processor_percent']:.0f}"),
                _("If it stays like that and you do not need it, close it from Task Manager.")))
    if load and float(load[2]) > cores * 1.5:
        findings.append(finding(
            NOTE, _("The processor has had more work than it can do for the last 15 minutes."),
            _("Task Manager shows which programs are responsible.")))
    if facts.get("days_since_restart", 0) > 14:
        findings.append(finding(
            NOTE, _("The PC has been running for {days} days.").format(days=f"{facts['days_since_restart']:.0f}"),
            _("A restart clears memory and finishes waiting updates.")))
    if not findings:
        findings.append(finding(OK, _("Memory and processor look fine right now.")))
    return {"name": "slow_pc", "title": _("Slow PC"), "findings": findings, "facts": facts}


# -- Wi-Fi and network ------------------------------------------------------
def wifi():
    facts, findings = {}, []
    if not shutil.which("nmcli"):
        return {"name": "wifi", "title": _("Wi-Fi and network"), "facts": facts,
                "findings": [finding(NOTE, _("The network cannot be checked on this PC."))]}
    devices = []
    for line in run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"]).splitlines():
        parts = nmcli_fields(line, 4)
        if len(parts) >= 4 and parts[1] in ("wifi", "ethernet"):
            devices.append({"device": parts[0], "type": parts[1], "state": parts[2], "network": parts[3]})
    facts["adapters"] = devices
    facts["wifi_switched_on"] = run(["nmcli", "radio", "wifi"]).strip() == "enabled"
    facts["internet_reachable"] = run(["nmcli", "-t", "-f", "CONNECTIVITY", "general"]).strip()
    for line in run(["nmcli", "-t", "-f", "IN-USE,SIGNAL,SSID", "device", "wifi", "list", "--rescan", "no"]).splitlines():
        parts = nmcli_fields(line, 3)
        if len(parts) == 3 and parts[0] == "*" and parts[1].isdigit():
            facts["wifi_signal_percent"] = int(parts[1])
    route = run(["ip", "route", "show", "default"]).split()
    gateway = route[route.index("via") + 1] if "via" in route else ""
    facts["router_address"] = gateway
    if gateway:
        answered = succeeds(["ping", "-c", "1", "-W", "2", gateway])
        # Without a ping command there is nothing to say about the router.
        if answered is not None:
            facts["router_answers"] = answered
    facts["names_resolve"] = names_resolve()

    wifi_devices = [entry for entry in devices if entry["type"] == "wifi"]
    connected = [entry for entry in devices if entry["state"] == "connected"]
    if not devices:
        findings.append(finding(PROBLEM, _("No network adapter was found."), _("A driver may be missing for this PC's Wi-Fi.")))
    elif wifi_devices and not facts["wifi_switched_on"]:
        findings.append(finding(PROBLEM, _("Wi-Fi is switched off."), _("Switch it on from the network icon on the taskbar.")))
    elif not connected:
        findings.append(finding(
            PROBLEM, _("The PC is not connected to any network."), _("Choose a network from the network icon on the taskbar.")))
    else:
        names = ", ".join(entry["network"] for entry in connected)
        if gateway and facts.get("router_answers") is False:
            findings.append(finding(PROBLEM, _("Connected to {names}, but the router does not answer.").format(names=names),
                                    _("Switch Wi-Fi off and on, then restart the router.")))
        elif not facts["names_resolve"] or facts["internet_reachable"] in ("none", "limited"):
            findings.append(finding(PROBLEM, _("Connected to {names}, but the internet cannot be reached.").format(names=names),
                                    _("The router or the internet provider may be down; other devices will show the same.")))
        elif facts["internet_reachable"] == "portal":
            findings.append(finding(NOTE, _("{names} wants you to sign in on a web page first.").format(names=names),
                                    _("Open the browser; the sign-in page should appear.")))
        else:
            findings.append(finding(OK, _("Connected to {names} and the internet is reachable.").format(names=names)))
        signal = facts.get("wifi_signal_percent")
        if signal is not None and signal < 35:
            findings.append(finding(NOTE, _("The Wi-Fi signal is weak ({signal}%).").format(signal=signal), _("Moving closer to the router helps.")))
    return {"name": "wifi", "title": _("Wi-Fi and network"), "findings": findings, "facts": facts}


# -- disk space ---------------------------------------------------------------
def disk():
    facts, findings = {}, []
    home = os.path.expanduser("~")
    try:
        usage = shutil.disk_usage(home)
    except OSError:
        usage = None
    if usage:
        facts["disk_size"] = gigabytes(usage.total)
        facts["disk_free"] = gigabytes(usage.free)
        facts["disk_free_percent"] = round(usage.free * 100 / usage.total)
    folders = []
    for line in run(["du", "-x", "-d", "1", "-B1", home], timeout=10).splitlines():
        size, _tab, path = line.partition("\t")
        if path and path != home and size.isdigit():
            folders.append((int(size), os.path.basename(path)))
    folders.sort(reverse=True)
    facts["largest_folders_in_home"] = [{"folder": name, "size": gigabytes(size)} for size, name in folders[:6]]
    trash = 0
    for line in run(["du", "-s", "-B1", os.path.join(home, ".local/share/Trash")], timeout=5).splitlines():
        if line.split("\t")[0].isdigit():
            trash = int(line.split("\t")[0])
    facts["recycle_bin"] = gigabytes(trash)

    if usage:
        free_percent = usage.free * 100 / usage.total
        free, total = gigabytes(usage.free), gigabytes(usage.total)
        if free_percent < 10:
            findings.append(finding(PROBLEM, _("The disk is almost full: {free} free of {total}.").format(free=free, total=total),
                                    _("Empty the Recycle Bin and remove large files you no longer need.")))
        elif free_percent < 20:
            findings.append(finding(NOTE, _("The disk is filling up: {free} free of {total}.").format(free=free, total=total)))
        else:
            findings.append(finding(OK, _("There is plenty of room: {free} free of {total}.").format(free=free, total=total)))
    if trash > 1024 ** 3:
        findings.append(finding(NOTE, _("The Recycle Bin holds {size}.").format(size=gigabytes(trash)),
                                _("Emptying it frees that space.")))
    if folders and folders[0][0] > 5 * 1024 ** 3:
        findings.append(finding(NOTE, _("The largest folder in your home is {folder} ({size}).").format(
            folder=folders[0][1], size=gigabytes(folders[0][0]))))
    return {"name": "disk", "title": _("Disk space"), "findings": findings, "facts": facts}


# -- crashed apps -------------------------------------------------------------
def crashes():
    facts, findings = {}, []
    listed = run(["coredumpctl", "list", "--since", "-7d", "--json=short", "--no-pager"], timeout=15)
    try:
        entries = json.loads(listed) if listed.strip() else []
    except ValueError:
        entries = []
    counts, latest = {}, {}
    for entry in entries:
        program = os.path.basename(str(entry.get("exe", "unknown")))
        counts[program] = counts.get(program, 0) + 1
        latest[program] = max(latest.get(program, 0), int(entry.get("time", 0)))
    facts["crashes_in_the_last_week"] = [
        {"program": program, "times": counts[program],
         "last": time.strftime("%Y-%m-%d %H:%M", time.localtime(latest[program] / 1_000_000))}
        for program in sorted(counts, key=counts.get, reverse=True)
    ]
    if not counts:
        findings.append(finding(OK, _("No program has crashed in the last week.")))
    for program in sorted(counts, key=counts.get, reverse=True)[:5]:
        level = PROBLEM if counts[program] >= 3 else NOTE
        findings.append(finding(
            level, crashed(program, counts[program]),
            _("If it keeps happening, check for updates in Settings > NozaOS Update and in the Store.") if level == PROBLEM else ""))
    return {"name": "crashes", "title": _("Crashed apps"), "findings": findings, "facts": facts}


# -- updates ------------------------------------------------------------------
def updates():
    facts, findings = {}, []
    try:
        status = json.loads(run(["rpm-ostree", "status", "--json"], timeout=20) or "{}")
    except ValueError:
        status = {}
    deployments = status.get("deployments", [])
    booted = next((entry for entry in deployments if entry.get("booted")), None)
    staged = next((entry for entry in deployments if entry.get("staged")), None)
    name = ""
    for line in read("/etc/os-release").splitlines():
        if line.startswith("PRETTY_NAME="):
            name = line.split("=", 1)[1].strip('"')
    facts["system"] = name
    if booted:
        facts["version_in_use"] = booted.get("version", "")
    if staged:
        facts["version_waiting_for_restart"] = staged.get("version", "")
    facts["previous_version_kept"] = any(not entry.get("booted") and not entry.get("staged") for entry in deployments)
    timer = run(["systemctl", "is-enabled", "rpm-ostreed-automatic.timer"]).strip()
    facts["automatic_updates"] = timer == "enabled"

    if not deployments:
        findings.append(finding(NOTE, _("The update status could not be read.")))
    elif staged:
        findings.append(finding(NOTE, _("An update is downloaded and starts the next time you restart."),
                                _("Restart when it suits you. Settings > NozaOS Update can do it.")))
    else:
        findings.append(finding(OK, _("The system is up to date as far as it has checked.")))
    if deployments and not facts["automatic_updates"]:
        findings.append(finding(NOTE, _("Automatic updates are switched off."), _("Settings > NozaOS Update checks by hand.")))
    return {"name": "updates", "title": _("Updates"), "findings": findings, "facts": facts}


CHECKUPS = {
    "slow_pc": (_("Slow PC"), _("Looks at memory, the processor and which programs are busiest."), slow_pc),
    "wifi": (_("Wi-Fi and network"), _("Looks at the connection, the router and the internet."), wifi),
    "disk": (_("Disk space"), _("Looks at free space and what takes the most room."), disk),
    "crashes": (_("Crashed apps"), _("Lists programs that crashed in the last week."), crashes),
    "updates": (_("Updates"), _("Says which version is in use and whether an update is waiting."), updates),
}


def available():
    return [{"name": name, "title": title, "about": about} for name, (title, about, _work) in CHECKUPS.items()]


def run_checkup(name):
    if name not in CHECKUPS:
        raise KeyError(name)
    return CHECKUPS[name][2]()


def as_text(result):
    """The findings in plain words, for a terminal or for someone without a model."""
    marks = {OK: _("OK"), NOTE: _("Note"), PROBLEM: _("Problem")}
    lines = [result["title"]]
    for entry in result["findings"]:
        lines.append(f"  {marks.get(entry['level'], marks[NOTE])}: {entry['text']}")
        if entry.get("advice"):
            lines.append(f"      {entry['advice']}")
    return "\n".join(lines)
