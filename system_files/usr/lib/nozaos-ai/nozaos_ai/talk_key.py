"""The key to hold for talking to the assistant: Win+H, unless the person
chose another in Settings > Shortcuts, where it is listed like every other.

The desktop's own shortcut service watches it, and tells the panel when it
goes down and when it is let go (main.qml of org.nozaos.assistant). It is
only given out where talking works, and taken back where it was removed.
"""

from .i18n import _

OWNER = "org.nozaos.assistant"
NAME = "talk"
WIN_H = 0x10000000 | ord("H")
_IS_DEFAULT, _IN_USE = 8, 2


def _identity():
    return [OWNER, NAME, _("NozaOS Assistant"), _("Talk to the assistant (hold)")]


def _ask(member, signature="()", *arguments):
    # Gio, not dbus: this is called from threads.
    from gi.repository import Gio, GLib
    name = "org.kde.KGlobalAccel"
    return Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
        "org.kde.kglobalaccel", "/kglobalaccel", name, member, GLib.Variant(signature, arguments), None,
        Gio.DBusCallFlags.NONE, 5000).unpack()


def keep(wanted):
    """Gives the key out, or takes it back."""
    try:
        if wanted:
            keys = [([WIN_H, 0, 0, 0],)]
            _ask("doRegister", "(as)", _identity())
            _ask("setShortcutKeys", "(asa(ai)u)", _identity(), keys, _IS_DEFAULT)
            # What the person chose before wins over what is given here.
            _ask("setShortcutKeys", "(asa(ai)u)", _identity(), keys, _IN_USE)
        else:
            _ask("setInactive", "(as)", _identity())
    except Exception:  # no desktop: the button in the panel still works
        pass


def words():
    """The key as people read it, such as "Win+H"; "" when there is none."""
    try:
        keys = _ask("shortcutKeys", "(as)", _identity())[0]
        return next((spell(key[0][0]) for key in keys if key[0][0]), "")
    except Exception:
        return ""


def spell(code):
    names = [name for bit, name in ((0x10000000, "Win"), (0x04000000, "Ctrl"), (0x08000000, "Alt"), (0x02000000, "Shift")) if code & bit]
    key = code & 0x01FFFFFF
    special = {0x20: _("Space"), **{0x01000030 + number: f"F{number + 1}" for number in range(35)}}
    letter = special.get(key) or (chr(key) if 0x20 < key < 0x110000 else "")
    return "+".join([*names, letter]) if letter else ""
