"""Makes a report out of what was collected, and sends it when asked to.

A report is plain text. The text the person is shown IS what is sent, byte
for byte: send() puts exactly those bytes on the wire and adds nothing of
its own to them.

send() is the only place in this program that opens a network connection,
together with health.py, which calls it.
"""

import json
import re
import urllib.error
import urllib.request

from .i18n import _
from .redact import GONE, Redactor

# The first line of every report, in every language: how the receiver
# knows what it was given.
MARKER = "NozaOS problem report, format 1"
HEALTH_MARKER = "NozaOS health note, format 1"
LIMIT = 200_000  # bytes; the receiver takes no more
TIMEOUT = 10  # seconds
REFERENCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{3,39}")


class NoAddress(Exception):
    """There is nowhere to send to, so nothing was sent."""


class NotSent(Exception):
    """Sending was tried and did not work. str() is for people."""


def heading(text):
    return [text, "-" * len(text)]


def build(facts, identity=None, limit=LIMIT):
    """The report as text, cleaned. `facts` is what collect.collect() gives."""
    redactor = Redactor(identity)
    clean = redactor.clean
    nothing = _("(nothing)")

    def value(text):
        return clean(text).strip() or _("(not known)")

    about = facts.get("version", {})
    lines = [MARKER, ""]
    lines += heading(_("What went wrong"))
    lines += [clean(facts.get("description", "")).strip() or _("(nothing was written)"), ""]

    lines += heading(_("This PC"))
    lines.append(_("System: {text}").format(text=value(about.get("name", ""))))
    lines.append(_("Version: {text}").format(text=value(about.get("detail", "") or about.get("version", ""))))
    lines.append(_("Built on: {text}").format(text=value(about.get("built", "")[:10])))
    lines.append(_("Image: {text}").format(text=value(about.get("image", ""))))
    lines.append(_("Standard or Nvidia: {text}").format(text=value(about.get("variant", ""))))
    lines.append(_("Maker and model: {text}").format(text=value(facts.get("model", ""))))
    lines.append(_("Processor: {text}").format(text=value(facts.get("processor", ""))))
    lines.append(_("Memory: {text}").format(text=value(facts.get("memory", ""))))
    lines.append(_("Graphics driver: {text}").format(text=value(", ".join(facts.get("graphics", [])))))
    lines.append(_("Language: {text}").format(text=value(facts.get("language", ""))))
    lines.append("")

    lines += heading(_("PC check-ups"))
    checkups = facts.get("checkups")
    if checkups is None:
        lines.append(_("(the check-ups are not on this PC)"))
    for entry in checkups or []:
        lines += clean(entry.get("text", ""), hide=entry.get("hide", ())).splitlines()
    lines.append("")

    failed = facts.get("failed", {})
    lines += heading(_("Services that failed"))
    units = [clean(unit) for unit in failed.get("system", []) + failed.get("session", [])]
    lines += units or [nothing]
    lines.append("")

    journal = facts.get("journal", {})
    session = clean("\n".join(journal.get("session", []))).splitlines()
    system = clean("\n".join(journal.get("system", []))).splitlines()

    def tail():
        out = heading(_("Warnings and errors since the PC started: your session"))
        out += session or [nothing]
        out.append("")
        out += heading(_("Warnings and errors since the PC started: the system"))
        out += system or [_("(nothing, or this account may not read them)")]
        return out

    # Too long for the receiver: the oldest lines of the logs go first.
    def size():
        return len(("\n".join(lines + tail()) + "\n").encode("utf-8"))

    while size() > limit and (session or system):
        longer = session if len(session) >= len(system) else system
        del longer[:max(1, len(longer) // 10)]
    text = "\n".join(lines + tail()) + "\n"
    # A last look: a name of this PC or its owner that is somehow still
    # there goes now, wherever it stands.
    for name in redactor.left_over(text):
        text = re.sub(re.escape(name), GONE, text, flags=re.I)
    if len(text.encode("utf-8")) > limit:  # the person wrote a book
        text = text.encode("utf-8")[:limit - 1].decode("utf-8", "ignore") + "\n"
    return text


def endpoint(address, what):
    return address.rstrip("/") + "/" + what


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A report goes to the address in the system's settings or nowhere:
    the receiver cannot pass it on to another address."""

    def redirect_request(self, *arguments, **named):
        return None


def post(text, url, timeout=TIMEOUT):
    """Sends `text`, and only `text`, to `url`. Returns the answer's body."""
    body = text.encode("utf-8")
    if len(body) > LIMIT:
        raise NotSent(_("The report is too large to send."))
    request = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "text/plain; charset=utf-8",
        # Says what is talking, and nothing about the PC it runs on.
        "User-Agent": "nozaos-report/1",
    })
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as answer:
            return answer.read(4096).decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        error.close()
        if error.code == 413:
            raise NotSent(_("The report is too large to send.")) from error
        if error.code == 429:
            raise NotSent(_("Too many reports were sent from here lately. Try again in an hour.")) from error
        raise NotSent(_("The receiver did not take the report (answer {code}).").format(code=error.code)) from error
    except (OSError, ValueError) as error:  # no network, no such name, timed out
        raise NotSent(_("The receiver could not be reached. Nothing was sent.")) from error


def send(report, address, timeout=TIMEOUT):
    """Sends the report and returns the receiver's short reference for it.

    With no address this does not touch the network at all."""
    if not address:
        raise NoAddress()
    answer = post(report, endpoint(address, "report"), timeout)
    try:
        reference = str(json.loads(answer).get("id", ""))
    except (ValueError, AttributeError):
        reference = ""
    # Shown to the person, so it is taken only if it looks like a reference.
    return reference if REFERENCE.fullmatch(reference) else ""
