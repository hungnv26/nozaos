"""The command nozaos-cloud-drives.

    nozaos-cloud-drives                        the windows
    nozaos-cloud-drives --list                 the connected drives, as JSON
    nozaos-cloud-drives --connect onedrive     also: dropbox, google
    nozaos-cloud-drives --reconnect NAME       sign in again
    nozaos-cloud-drives --mount NAME           turn a drive on (and at every sign-in)
    nozaos-cloud-drives --unmount NAME         turn it off
    nozaos-cloud-drives --disconnect NAME      take it off this PC
    nozaos-cloud-drives --open NAME            show it in Files
    … --dry-run                                print the commands, run none

NAME is what --list gives as "name": onedrive, dropbox, onedrive-2, google.

--connect opens the provider's sign-in page in the browser and waits for
it. Nothing here takes a password, on the command line or anywhere else.
"""

import argparse
import json
import sys

from . import drives, providers
from . import tools as running
from .i18n import _

DONE, PROBLEM, USAGE, STOPPED = 0, 1, 2, 3


def say(text):
    print(text, file=sys.stderr)


def parser():
    made = argparse.ArgumentParser(
        prog="nozaos-cloud-drives",
        description=_("Shows your OneDrive, Dropbox or Google Drive as a folder in Files. You sign in on the "
                      "provider's own page in the browser; no password is asked for here. Without options, "
                      "the windows open."),
    )
    made.add_argument("--list", action="store_true", help=_("print the connected drives and how each is doing, as JSON"))
    made.add_argument("--connect", metavar="PROVIDER",
                      help=_("connect a drive: {names}").format(names=", ".join(p.key for p in providers.OFFERED)))
    made.add_argument("--reconnect", metavar="NAME", help=_("sign a connected drive in again"))
    made.add_argument("--mount", metavar="NAME", help=_("turn a drive on, now and at every sign-in"))
    made.add_argument("--unmount", metavar="NAME", help=_("turn a drive off; it stays connected"))
    made.add_argument("--disconnect", metavar="NAME",
                      help=_("take a drive off this PC; nothing in the cloud is deleted"))
    made.add_argument("--open", metavar="NAME", help=_("show a drive in Files"))
    made.add_argument("--force", action="store_true",
                      help=_("with --disconnect: go on even when files have not finished uploading"))
    made.add_argument("--dry-run", action="store_true", help=_("print the commands instead of running them"))
    return made


def show(status):
    print(json.dumps(status, indent=2, ensure_ascii=False))


def main(argv=None):
    options = parser().parse_args(argv)
    asked = [name for name in ("list", "connect", "reconnect", "mount", "unmount", "disconnect", "open")
             if getattr(options, name)]
    if len(asked) > 1:
        say(_("One thing at a time: {options}").format(options=", ".join("--" + name for name in asked)))
        return USAGE
    if not asked:
        if options.dry_run or options.force:
            say(_("Add what to do, for example --connect onedrive. Without any option the windows open."))
            return USAGE
        from . import screens

        return screens.main()

    cloud = drives.Cloud(running.Tools(dry_run=options.dry_run))
    try:
        if options.list:
            show({"drives": cloud.list()})
        elif options.connect:
            kind = providers.get(options.connect)
            if kind is not None and kind.via == "rclone" and kind.backend != "alias" and not options.dry_run:
                say(_("Your browser opens the sign-in page. Sign in there; this waits. Ctrl+C stops waiting."))
            status = cloud.connect(options.connect)
            if not options.dry_run:
                show(status)
        elif options.reconnect:
            status = cloud.reconnect(options.reconnect)
            if not options.dry_run:
                show(status)
        elif options.mount:
            status = cloud.mount(options.mount)
            if not options.dry_run:
                show(status)
        elif options.unmount:
            status = cloud.unmount(options.unmount)
            if not options.dry_run:
                show(status)
        elif options.disconnect:
            cloud.disconnect(options.disconnect, force=options.force)
            if not options.dry_run:
                say(_("Disconnected. Nothing in the cloud was deleted."))
        elif options.open:
            if not cloud.open(options.open):
                say(_("Files could not be opened."))
                return PROBLEM
    except drives.Trouble as trouble:
        say(trouble.text)
        return PROBLEM
    except drives.NotUploaded as waiting:
        say(_("These files have not finished uploading:"))
        for file in waiting.files[:20]:
            say("  " + file)
        say(_("Turn the drive on and wait a little, or add --force to disconnect anyway. With --force the "
              "changes to these files are lost."))
        return PROBLEM
    except (running.Stopped, KeyboardInterrupt):
        say(_("Stopped."))
        return STOPPED
    return DONE
