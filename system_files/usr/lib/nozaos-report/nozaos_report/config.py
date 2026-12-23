"""Where reports go, and whether the health note is switched on.

Where they go is the system's business and is read from two files, the
second winning over the first:

    /usr/share/nozaos/report.conf    comes with NozaOS
    /etc/nozaos/report.conf          an administrator's own

    address = https://example.org/api

NozaOS ships with an empty address. With an empty address nothing is ever
sent and no network connection is opened: "Report a problem" then only
offers to save the report or copy it.

Whether the health note is sent is each person's own choice, off until they
switch it on:

    ~/.config/nozaos/report.conf     health_note = on
"""

import os
import pathlib
import urllib.parse

SYSTEM_FILES = ("/usr/share/nozaos/report.conf", "/etc/nozaos/report.conf")
ON = ("on", "yes", "true", "1")


def read_conf(path):
    """{name: value} of a file of "name = value" lines. {} when it is missing."""
    values = {}
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                name, equals, value = line.partition("=")
                if equals and line[:1] not in ("#", ";", "["):
                    values[name.strip().lower()] = value.strip()
    except (OSError, UnicodeDecodeError):
        pass
    return values


def system_files():
    # NOZAOS_REPORT_CONF_FILES (a list with ":" between) is for tests.
    listed = os.environ.get("NOZAOS_REPORT_CONF_FILES")
    return tuple(listed.split(":")) if listed is not None else SYSTEM_FILES


def valid_address(address):
    """Whether reports may be sent to this address: https only. Plain http
    is taken for this PC itself, which is what the tests send to."""
    try:
        parts = urllib.parse.urlsplit(address)
        host = parts.hostname or ""
    except ValueError:
        return False
    if parts.username or parts.password or parts.query or parts.fragment or not host:
        return False
    if parts.scheme == "https":
        return True
    return parts.scheme == "http" and host in ("127.0.0.1", "localhost", "::1")


def address(files=None):
    """Where reports go; "" when nowhere. An address that cannot be used
    counts as none."""
    found = ""
    for path in files if files is not None else system_files():
        values = read_conf(path)
        if "address" in values:
            found = values["address"]
    found = found.strip().rstrip("/")
    return found if found and valid_address(found) else ""


def user_file():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return pathlib.Path(base) / "nozaos" / "report.conf"


def health_note_on(path=None):
    return read_conf(path or user_file()).get("health_note", "").lower() in ON


def set_health_note(on, path=None):
    """Writes the person's choice, keeping whatever else is in the file."""
    path = pathlib.Path(path or user_file())
    lines = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        pass
    lines = [line for line in lines if line.partition("=")[0].strip().lower() != "health_note"]
    if not lines:
        lines = ["# NozaOS reports: this person's choices. See \"Report a problem\"."]
    lines.append(f"health_note = {'on' if on else 'off'}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
