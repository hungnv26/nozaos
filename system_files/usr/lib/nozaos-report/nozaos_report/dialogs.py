"""The screens of "Report a problem", shown with kdialog.

The screen that matters is show_report(): it shows the report whole, and the
text it is given is the text that is sent. kdialog reads "\\n" in a message
as a line break, so every backslash is doubled on the way in and arrives as
itself. The message is shown as plain text because its first line, which is
ours, has nothing in it that looks like HTML.
"""

import contextlib
import os
import shutil
import subprocess

from .i18n import _

SEND, SAVE, COPY, CANCEL = "send", "save", "copy", "cancel"
ICON = "tools-report-bug"
# One argument of a command can be 128 kB long, and no longer.
LONGEST_MESSAGE = 120_000


def available():
    """Whether screens can be shown: kdialog is there and so is a desktop."""
    desktop = os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")
    return bool(shutil.which("kdialog") and desktop)


def literal(text):
    """`text` so that kdialog shows it as it is."""
    return text.replace("\\", "\\\\")


def kdialog(*arguments):
    """Runs kdialog; returns (how it ended, what it printed)."""
    command = ["kdialog", "--title", _("Report a problem"), "--icon", ICON, *arguments]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False)
    except OSError:
        return 1, ""
    return done.returncode, done.stdout


def what_went_wrong():
    """The first screen. The person's words, or None when they closed it."""
    code, typed = kdialog(
        "--textinputbox",
        literal(_("What went wrong? Say what you did and what happened.\n\n"
                  "Next you will see the whole report. Nothing is sent before you have read it.")),
        "", "640", "320")
    return typed.strip() if code == 0 else None


@contextlib.contextmanager
def busy():
    """A small note while the report is being put together, which takes
    some seconds."""
    note = None
    with contextlib.suppress(OSError):
        note = subprocess.Popen(
            ["kdialog", "--title", _("Report a problem"), "--icon", ICON, "--passivepopup",
             _("Putting the report together…"), "30"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        yield
    finally:
        if note is not None:
            with contextlib.suppress(OSError):
                note.terminate()
                note.wait(timeout=5)


def report_message(report, address):
    """What the second screen shows: one heading of ours, then the report,
    unchanged."""
    if address:
        heading = _("This is everything that will be sent") + "\n" + _(
            "It goes to {address} when you choose Send. Nothing else goes with it.").format(address=address)
    else:
        heading = _("This is the whole report") + "\n" + _(
            "NozaOS has no address to send reports to yet, so nothing is sent. "
            "You can save the report or copy it, and give it to whoever helps you.")
    return heading + "\n\n" + report


def fits(report, address):
    return len(literal(report_message(report, address)).encode("utf-8")) <= LONGEST_MESSAGE


def show_report(report, address):
    """The second screen: the whole report and what to do with it.

    Returns SEND, SAVE, COPY or CANCEL. SEND is only offered, and only
    ever returned, when there is an address to send to.
    """
    message = literal(report_message(report, address))
    if address:
        labels = (SEND, _("Send")), (SAVE, _("Save to a file"))
    else:
        labels = (SAVE, _("Save to a file")), (COPY, _("Copy to clipboard"))
    code, _printed = kdialog(
        "--geometry", "1000x680",
        "--yes-label", labels[0][1], "--no-label", labels[1][1], "--cancel-label", _("Cancel"),
        "--yesnocancel", message)
    return {0: labels[0][0], 1: labels[1][0]}.get(code, CANCEL)


def save_as():
    """Asks where to save. The file's path, or None."""
    start = os.path.join(os.path.expanduser("~"), _("nozaos-report.txt"))
    code, chosen = kdialog("--getsavefilename", start, _("Text files (*.txt)"))
    chosen = chosen.strip()
    return chosen if code == 0 and chosen else None


def copy(text):
    """Puts the text on the clipboard. True when that worked."""
    commands = (
        ["busctl", "--user", "call", "org.kde.klipper", "/klipper", "org.kde.klipper.klipper",
         "setClipboardContents", "s", text],
        ["wl-copy", "--type", "text/plain;charset=utf-8"],
    )
    for command in commands:
        if not shutil.which(command[0]):
            continue
        try:
            # wl-copy stays behind to hand the text out and keeps what it
            # was given open, so its output is not waited for.
            done = subprocess.run(command, input=None if command[0] == "busctl" else text, text=True,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return True
    return False


def tell(text):
    kdialog("--msgbox", literal(text))


def problem(text):
    kdialog("--sorry", literal(text))


def ask_health_note(note, address):
    """Shows the health note and where it goes. True for "send"."""
    message = _(
        "This PC runs another version of NozaOS than last time, and you asked to let the project know "
        "how updates go.\n\n"
        "This note is everything that will be sent, to {address}:").format(address=address)
    message += "\n\n" + note.rstrip("\n") + "\n\n" + _(
        "It says nothing about you or this PC. You can switch these notes off with: "
        "nozaos-report-problem --health-switch off")
    code, _printed = kdialog("--yes-label", _("Send"), "--no-label", _("Don't send"), "--yesno", literal(message))
    return code == 0
