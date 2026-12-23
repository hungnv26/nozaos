"""The windows, drawn by kdialog.

    the first window     what this is and its limits, the connected drives
                         and how each is doing, and what can be done
    connect              a word on what happens, then the browser; a small
                         window waits and can stop the waiting
    a drive's own menu   open, turn on or off, connect again, disconnect

The waiting window is a kdialog started next to rclone: whichever ends
first ends the other. Closing the window is "stop waiting".
"""

import contextlib
import shutil
import subprocess
import sys

from . import drives, providers
from . import tools as running
from .i18n import _

ICON = "folder-cloud"


def title():
    return _("Cloud drives")


def kdialog(*arguments):
    """Shows a window and returns (was it accepted?, what it printed)."""
    done = subprocess.run(["kdialog", "--title", title(), "--icon", ICON, *arguments],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return done.returncode == 0, done.stdout.strip("\n")


def tell(text):
    kdialog("--msgbox", text)


def sorry(text):
    kdialog("--sorry", text)


def ask(text, yes, no):
    return kdialog("--yesno", text, "--yes-label", yes, "--no-label", no)[0]


def menu(text, options):
    """One of several: options are (tag, what the person reads). Returns
    the tag, or None when the window was closed."""
    arguments = ["--menu", text]
    for tag, label in options:
        arguments += [tag, label]
    accepted, tag = kdialog(*arguments)
    return tag.strip() if accepted and tag.strip() else None


def soon(text):
    """A note in the corner that goes away by itself."""
    running.Tools().start(["kdialog", "--title", title(), "--icon", ICON, "--passivepopup", text, "6"])


@contextlib.contextmanager
def browser_wait(product, maker):
    """The window shown while the person signs in in the browser. Gives a
    function that says whether the window was closed."""
    text = "\n\n".join([
        _("Your browser has opened the sign-in page of {maker}. Sign in there and allow access to {product}.").format(
            maker=maker, product=product),
        _("The page asks to let “rclone” use your files. rclone is the free program NozaOS uses to show the "
          "drive; it runs on this PC only."),
        _("This window closes by itself when you are done. To stop waiting, close it."),
    ])
    window = None
    with contextlib.suppress(OSError):
        window = subprocess.Popen(["kdialog", "--title", title(), "--icon", ICON, "--msgbox", text,
                                   "--ok-label", _("Stop waiting")],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        yield (lambda: window.poll() is not None) if window is not None else None
    finally:
        if window is not None and window.poll() is None:
            window.terminate()
            with contextlib.suppress(subprocess.TimeoutExpired):
                window.wait(5)


def pick_drive(choices, preferred):
    """An account with several drives: which one. choices are (id, name)."""
    arguments = ["--radiolist", _("This account has several drives. Which one do you want in Files?\n\n"
                                  "Your own files are usually in the one marked “personal” or “business”.")]
    for value, label in choices:
        arguments += [value, label, "on" if value == preferred else "off"]
    accepted, picked = kdialog(*arguments)
    picked = picked.strip().strip('"')
    return picked if accepted and picked in [value for value, _label in choices] else None


def intro():
    return "\n".join([
        _("Your OneDrive, Dropbox or Google Drive as a folder in Files."),
        "",
        _("• Files are fetched when you open them, so the drive needs a connection to the internet. It is not "
          "a full copy to use offline."),
        _("• You sign in on the provider's own page. NozaOS never sees your password."),
        _("• OneDrive and Dropbox are reached with rclone, a free program, under rclone's own registration with "
          "the provider. Many people share it, and the providers sometimes slow it down."),
    ])


def first_window(listed):
    lines = [intro(), ""]
    options = []
    if listed:
        lines.append(_("Connected:"))
    for status in listed:
        lines.append(_("• {title}: {message}").format(title=status["title"], message=status["message"]))
        options.append(("drive:" + status["name"], status["title"]))
    for provider in providers.OFFERED:
        options.append(("connect:" + provider.key, _("Connect {provider}").format(provider=provider.label())))
    return menu("\n".join(lines), options)


def open_offer(cloud, status, text):
    if ask(text, _("Open folder"), _("Close")):
        cloud.open(status["name"])


def connect(cloud, key):
    provider = providers.get(key)
    if provider is None:
        return
    if provider.via == "kde":
        if not ask("\n\n".join([
            _("Google Drive is set up in Settings, on the Online Accounts page: add your Google account there. "
              "The sign-in is Google's own."),
            _("After that your files are in Files, under “Google Drive” in the sidebar. They are fetched when "
              "you open them."),
        ]), _("Open Online Accounts"), _("Cancel")):
            return
        try:
            cloud.connect(key)
        except drives.Trouble as trouble:
            sorry(trouble.text)
        return
    if not ask("\n\n".join([
        _("Your browser will open the sign-in page of {maker}. You sign in there, not here, and NozaOS never "
          "sees your password.").format(maker=provider.maker),
        _("The page asks to let “rclone” use your files: that is the free program NozaOS uses for this."),
        _("With an account from work or school, the organisation decides whether this is allowed. If the page "
          "says an administrator has to approve it, it cannot be connected until they do."),
    ]), _("Continue"), _("Cancel")):
        return
    try:
        status = cloud.connect(key, pick_drive, lambda: browser_wait(provider.product, provider.maker))
    except running.Stopped:
        return
    except drives.Trouble as trouble:
        if any(one.provider == provider.key for one in drives.load()):
            start = _("{provider} is connected, but it is not showing yet.").format(provider=provider.product)
        else:
            start = _("{provider} could not be connected.").format(provider=provider.product)
        sorry(start + "\n\n" + trouble.text)
        return
    if status["mounted"]:
        open_offer(cloud, status, _("{title} is connected. It is in Files, in the sidebar, and comes back every "
                                    "time you sign in to this PC.").format(title=status["title"]))
    else:
        sorry(_("{provider} is connected, but it is not showing yet.").format(provider=status["title"]) + "\n\n"
              + status["message"])


def disconnect(cloud, status):
    if not ask("\n\n".join([
        _("Disconnect {title} from this PC?").format(title=status["title"]),
        _("Its folder leaves Files and the sign-in is removed from this PC. Nothing in the cloud is deleted."),
    ]), _("Disconnect"), _("Cancel")):
        return
    try:
        try:
            cloud.disconnect(status["name"])
        except drives.NotUploaded as waiting:
            names = "\n".join("• " + file for file in waiting.files[:10])
            if not ask("\n\n".join([
                _("These files have not finished uploading:"), names,
                _("If you disconnect now, the changes to them are lost."),
            ]), _("Disconnect anyway"), _("Keep it connected")):
                return
            cloud.disconnect(status["name"], force=True)
    except drives.Trouble as trouble:
        sorry(trouble.text)
        return
    if status["via"] == "kde":
        tell(_("Google Drive is out of the sidebar. Your Google account is still in Settings, under Online "
               "Accounts; remove it there if you want to sign out."))
    else:
        tell(_("{title} is disconnected. To take away rclone's permission as well, do that in your account "
               "on the provider's website.").format(title=status["title"]))


def drive_window(cloud, status):
    name = status["name"]
    options = [("open", _("Open in Files"))]
    if status["via"] == "kde":
        options.append(("again", _("Open Online Accounts")))
    else:
        if status["mounted"] or status["state"] == drives.STARTING:
            options.append(("off", _("Turn off")))
        else:
            options.append(("on", _("Turn on")))
        options.append(("again", _("Connect again")))
    options.append(("disconnect", _("Disconnect")))
    name_shown = status["title"]
    if status["maker"] and status["maker"] not in name_shown:
        name_shown = _("{title} ({maker})").format(title=status["title"], maker=status["maker"])
    picked = menu(name_shown + "\n\n" + status["message"], options)
    try:
        if picked == "open":
            cloud.open(name)
        elif picked == "on":
            soon(_("Turning {title} on…").format(title=status["title"]))
            now = cloud.mount(name)
            if not now["mounted"]:
                sorry(now["message"])
        elif picked == "off":
            cloud.unmount(name)
        elif picked == "again":
            if status["via"] == "kde":
                cloud.reconnect(name)
            else:
                now = cloud.reconnect(name, pick_drive, lambda: browser_wait(status["title"], status["maker"]))
                if not now["mounted"]:
                    sorry(now["message"])
        elif picked == "disconnect":
            disconnect(cloud, status)
    except running.Stopped:
        pass
    except drives.Trouble as trouble:
        sorry(trouble.text)


def main():
    if not shutil.which("kdialog"):
        print(_("The windows need kdialog, which was not found. See: nozaos-cloud-drives --help"), file=sys.stderr)
        return 1
    cloud = drives.Cloud()
    while True:
        listed = cloud.list()
        picked = first_window(listed)
        if picked is None:
            return 0
        kind, _colon, value = picked.partition(":")
        if kind == "connect":
            connect(cloud, value)
        elif kind == "drive":
            status = next((one for one in listed if one["name"] == value), None)
            if status is not None:
                drive_window(cloud, status)
