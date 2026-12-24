"""Opening the assistant's panel from outside it (change plan, section 15).

The box on the taskbar is part of the panel's own widget. Everything else
that leads to the assistant goes through here: "Ask the assistant" on a
file, "Ask about this page" in Settings, a line in Tips, a notice that
offers help. Each of them hands over a small request:

    ask      a question that is asked at once
    fill     words put into the field, for the person to send or change
    about    what the person was looking at; it goes along with their
             next question and is shown above the field until then
    checkup  a PC check-up to run in the panel

The request goes to the service (Open), which passes it on as a signal
(Opened) that the widget on the taskbar listens for.

What comes in through a link (nozaos-ask:...) is never asked at once: a
link can come from a web page, and a question that is asked is, at the
higher levels of control, something the assistant may act on. Words from a
link only fill the field. "ask" is for NozaOS's own programs on this PC.
"""

import json
import os
import urllib.parse

from . import checkups
from .i18n import _

SCHEME = "nozaos-ask"
LIMITS = {"ask": 2000, "fill": 2000, "about": 600, "checkup": 40}


def _plain(text, limit):
    """One line of ordinary text, cut to `limit` characters."""
    text = "".join(letter if letter.isprintable() else " " for letter in str(text))
    return " ".join(text.split())[:limit]


def clean(request):
    """The request with only what the panel understands in it."""
    kept = {}
    if not isinstance(request, dict):
        return kept
    for name, limit in LIMITS.items():
        value = request.get(name)
        if isinstance(value, str) and _plain(value, limit):
            kept[name] = _plain(value, limit)
    if "checkup" in kept and kept["checkup"] not in checkups.CHECKUPS:
        del kept["checkup"]
    return kept


def from_link(link):
    """The request in a nozaos-ask: link. A question in it only fills the field."""
    parts = urllib.parse.urlsplit(str(link))
    if parts.scheme != SCHEME:
        return {}
    given = {name: values[-1] for name, values in urllib.parse.parse_qs(parts.query).items()}
    request = clean(given)
    if "ask" in request:
        request["fill"] = request.pop("ask")
    # "page": the name of the Settings page the link was pressed on.
    page = _plain(given.get("page", ""), 80)
    if page and "about" not in request:
        request["about"] = about_page(page)
    return request


def about_file(path):
    """What to tell the assistant about a file somebody right-clicked."""
    path = os.path.abspath(os.path.expanduser(str(path)))
    kind = _("folder") if os.path.isdir(path) else _("file")
    return _("The {kind} \"{name}\" in {folder}").format(
        kind=kind, name=os.path.basename(path) or path, folder=os.path.dirname(path) or "/")


def about_page(name):
    return _("The Settings page \"{name}\"").format(name=name)


def from_words(words):
    """The request for `nozaos-ai panel WORDS...`; None when it is not understood."""
    if not words:
        return {}
    kind, rest = words[0], " ".join(words[1:])
    if kind == "link":
        return from_link(rest)
    if not rest:
        return None
    if kind in ("ask", "fill", "about", "checkup"):
        return clean({kind: rest})
    if kind == "file":
        return clean({"about": about_file(rest)})
    if kind == "page":
        return clean({"about": about_page(rest)})
    return None


def send(request):
    """Hands the request to the panel. True when the service took it."""
    import dbus
    from .service import BUS_NAME, INTERFACE, OBJECT_PATH
    try:
        proxy = dbus.Interface(dbus.SessionBus().get_object(BUS_NAME, OBJECT_PATH), INTERFACE)
        return json.loads(str(proxy.Open(json.dumps(clean(request)), timeout=20))).get("ok") is True
    except (dbus.DBusException, ValueError):
        return False
