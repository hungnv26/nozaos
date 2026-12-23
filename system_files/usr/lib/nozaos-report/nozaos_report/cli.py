"""The nozaos-report-problem command. See `nozaos-report-problem --help`."""

import argparse
import sys

from . import collect, config, dialogs, health, report
from .i18n import _


def make_report(description, system=None, fits=None):
    """The cleaned report for this PC. `fits` may refuse a report that is
    too long to show; a shorter one is then made from the same facts."""
    facts, who = collect.collect(description, system)
    text = report.build(facts, who)
    limit = report.LIMIT
    while fits is not None and not fits(text) and limit > 10_000:
        limit = limit * 2 // 3
        text = report.build(facts, who, limit=limit)
    return text


def save(text, path):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def screens(ui=dialogs, system=None, address=None):
    """"Report a problem" with its three screens. Returns the exit code."""
    if not ui.available():
        print(_("Report a problem needs the desktop. In a terminal, use: nozaos-report-problem --print"),
              file=sys.stderr)
        return 1
    description = ui.what_went_wrong()
    if description is None:
        return 0
    address = config.address() if address is None else address
    with ui.busy():
        text = make_report(description, system, fits=lambda candidate: ui.fits(candidate, address))
    while True:
        choice = ui.show_report(text, address)
        if choice == dialogs.SEND and address:
            try:
                # `text` is what was on the screen, and it is what goes.
                reference = report.send(text, address)
            except report.NotSent as error:
                ui.problem(str(error) + "\n\n" + _("You can save the report instead."))
                continue
            if reference:
                ui.tell(_("The report was sent. Thank you.\n\nIts reference is {reference}. "
                          "Keep it if you want to ask about this report later.").format(reference=reference))
            else:
                ui.tell(_("The report was sent. Thank you."))
            return 0
        if choice == dialogs.SAVE:
            path = ui.save_as()
            if path is None:
                continue
            try:
                save(text, path)
            except OSError:
                ui.problem(_("The report could not be saved there. Choose another place."))
                continue
            ui.tell(_("The report was saved. Nothing was sent."))
            return 0
        if choice == dialogs.COPY:
            if ui.copy(text):
                ui.tell(_("The report was copied. Paste it where you ask for help. Nothing was sent."))
                return 0
            ui.problem(_("The report could not be copied. Save it to a file instead."))
            continue
        return 0


def health_note(dry_run, ui=dialogs, system=None, out=sys.stdout):
    if dry_run:
        found = health.dry_run(system)
        happened = {health.UPDATED: _("NozaOS was updated since the last look."),
                    health.WENT_BACK: _("NozaOS went back to an earlier version since the last look."),
                    None: _("The version is the same as at the last look, so no note is due.")}[found["happened"]]
        if found["first"]:
            happened = _("The version has not been looked at before, so no note is due.")
        lines = [
            _("The health note is switched on.") if found["switched_on"] else _("The health note is switched off."),
            _("Notes go to: {address}").format(address=found["address"]) if found["address"]
            else _("There is no address to send notes to."),
            happened,
            "",
            _("A note is these lines and nothing else:"),
            "",
            found["note"],
            _("A note would be sent now, after asking you.") if found["would_send"]
            else _("Nothing would be sent now."),
        ]
        out.write("\n".join(lines) + "\n")
        return 0
    ask = ui.ask_health_note if ui.available() else (lambda note, address: False)
    done, _note = health.run(ask, system)
    return 0 if done != health.WAITING else 1


def main(arguments=None, out=sys.stdout):
    parser = argparse.ArgumentParser(
        prog="nozaos-report-problem",
        description=_("Makes a report about a problem with this PC, shows it whole, and sends it only if "
                      "you say so. Without options it opens the Report a problem window."))
    parser.add_argument("--print", action="store_true", dest="show",
                        help=_("print the report and send nothing"))
    parser.add_argument("--save", metavar="FILE", help=_("save the report to FILE and send nothing"))
    parser.add_argument("--description", metavar="TEXT", default="",
                        help=_("what went wrong, for --print and --save"))
    parser.add_argument("--health-note", action="store_true",
                        help=_("after an update: show the health note and ask before sending it, "
                               "if you switched that on"))
    parser.add_argument("--dry-run", action="store_true",
                        help=_("with --health-note: only say what would be sent"))
    parser.add_argument("--health-switch", choices=("on", "off"),
                        help=_("switch the health note after updates on or off for your account"))
    parser.add_argument("--status", action="store_true", help=_("say where reports go and what is switched on"))
    options = parser.parse_args(arguments)

    if options.health_switch:
        config.set_health_note(options.health_switch == "on")
        out.write((_("The health note is switched on.") if options.health_switch == "on"
                   else _("The health note is switched off.")) + "\n")
        return 0
    if options.status:
        address = config.address()
        out.write((_("Reports go to: {address}").format(address=address) if address
                   else _("There is no address to send reports to. Nothing can be sent from this PC.")) + "\n")
        out.write((_("The health note is switched on.") if config.health_note_on()
                   else _("The health note is switched off.")) + "\n")
        return 0
    if options.health_note:
        return health_note(options.dry_run, out=out)
    if options.show or options.save:
        text = make_report(options.description)
        if options.save:
            try:
                save(text, options.save)
            except OSError as error:
                print(_("The report could not be saved: {reason}").format(reason=error.strerror or error),
                      file=sys.stderr)
                return 1
            out.write(_("The report was saved. Nothing was sent.") + "\n")
        else:
            out.write(text)
        return 0
    return screens()
