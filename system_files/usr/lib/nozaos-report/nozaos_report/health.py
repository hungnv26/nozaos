"""The health note: one small count after an update, for people who said yes.

After NozaOS was updated, or went back to the version before, a PC whose
owner switched this on tells the project three things:

    Version: 0.1 (2026-12-23)       the version and the day it was built
    Variant: standard               standard or Nvidia
    Result: updated                 updated, or went back

That is the whole message. It holds nothing that tells one PC from another:
no machine id, no made-up id, no name, no time. The receiver adds one to a
counter and keeps nothing else. It is how the project sees that an update
makes many PCs go back, without knowing which.

Off by default (config.health_note_on). When it is on and a note is due, the
person is shown the note and asked, every time, before it goes; a note is
due once per version at most. What was seen and sent last is remembered in
~/.local/state/nozaos/report-health.json, on the PC only.
"""

import json
import os
import pathlib

from . import collect, config, report

UPDATED, WENT_BACK = "updated", "went back"
RETRIES = 5

# What run() answers.
FIRST, NOTHING_NEW, OFF, NO_ADDRESS, ALREADY, DECLINED, SENT, WAITING = (
    "first", "nothing-new", "off", "no-address", "already", "declined", "sent", "waiting")


def state_file():
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return pathlib.Path(base) / "nozaos" / "report-health.json"


def load_state(path=None):
    try:
        state = json.loads(pathlib.Path(path or state_file()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def save_state(state, path=None):
    path = pathlib.Path(path or state_file())
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix(".new")
    scratch.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(scratch, path)


def current(system=None):
    """Which NozaOS is running: {"version", "built", "variant"}."""
    about = collect.version(system or collect.System())
    return {"version": about["version"], "built": about["built"], "variant": about["variant"]}


def version_key(version):
    """"0.10" after "0.9": the numbers of a version, for comparing."""
    numbers = []
    for part in version.replace("-", ".").split("."):
        digits = "".join(c for c in part if c.isdigit())
        numbers.append(int(digits) if digits else 0)
    return numbers


def same(one, other):
    if one.get("version") != other.get("version") or one.get("variant") != other.get("variant"):
        return False
    # The day it was built cannot always be read; then the version decides.
    return not (one.get("built") and other.get("built")) or one["built"] == other["built"]


def what_happened(state, now):
    """UPDATED, WENT_BACK, or None when this version was seen last time
    too (or nothing was ever seen: a new PC has not been updated)."""
    seen = state.get("seen")
    if not isinstance(seen, dict) or same(seen, now):
        return None
    if seen.get("built") and now.get("built") and seen["built"] != now["built"]:
        return UPDATED if now["built"] > seen["built"] else WENT_BACK
    if version_key(now.get("version", "")) == version_key(seen.get("version", "")):
        return UPDATED  # the same version in the other variant
    return UPDATED if version_key(now.get("version", "")) > version_key(seen.get("version", "")) else WENT_BACK


def note(now, outcome):
    """The note, whole. These lines are everything that is sent."""
    version = now.get("version", "") or "unknown"
    if now.get("built"):
        version += f" ({now['built'][:10]})"
    return "\n".join((
        report.HEALTH_MARKER,
        f"Version: {version}",
        f"Variant: {now.get('variant', 'standard')}",
        f"Result: {outcome}",
    )) + "\n"


def run(ask, system=None, address=None, switched_on=None, path=None):
    """Looks whether a note is due and, if the person agrees, sends it.

    ask(text, address) shows the person the note and where it goes, and
    returns True for "send". Without a yes nothing is sent.

    Returns (what was done, the note or "").
    """
    now = current(system)
    state = load_state(path)
    address = config.address() if address is None else address
    switched_on = config.health_note_on() if switched_on is None else switched_on

    # A note the person agreed to that could not be delivered (no network
    # at that moment): the same text, tried again, without asking twice.
    waiting = state.get("waiting")
    if isinstance(waiting, dict) and same(waiting.get("for", {}), now) and waiting.get("outcome") in (UPDATED, WENT_BACK):
        text = note(now, waiting["outcome"])
        if not (switched_on and address):
            state.pop("waiting", None)
            save_state(state, path)
            return (NO_ADDRESS if switched_on else OFF), ""
        return _deliver(text, address, state, now, waiting["outcome"], path, waiting.get("tries", 0))
    if waiting is not None:  # for a version that is no longer the one in use
        state.pop("waiting", None)
        save_state(state, path)

    outcome = what_happened(state, now)
    if outcome is None:
        first = not isinstance(state.get("seen"), dict)
        if first:
            state["seen"] = now
            save_state(state, path)
        return (FIRST if first else NOTHING_NEW), ""

    # Whatever is decided below, this change of version is dealt with once.
    state["seen"] = now
    save_state(state, path)
    if not switched_on:
        return OFF, ""
    if not address:
        return NO_ADDRESS, ""
    if isinstance(state.get("sent"), dict) and same(state["sent"], now):
        return ALREADY, ""
    text = note(now, outcome)
    if not ask(text, address):
        return DECLINED, text
    return _deliver(text, address, state, now, outcome, path, 0)


def _deliver(text, address, state, now, outcome, path, tries):
    try:
        report.post(text, report.endpoint(address, "health"))
    except report.NotSent:
        if tries + 1 >= RETRIES:
            state.pop("waiting", None)
        else:
            state["waiting"] = {"for": now, "outcome": outcome, "tries": tries + 1}
        save_state(state, path)
        return WAITING, text
    state.pop("waiting", None)
    state["sent"] = now
    save_state(state, path)
    return SENT, text


def dry_run(system=None, address=None, switched_on=None, path=None):
    """What run() would do, without doing it: nothing is sent, nothing is
    written, no network connection is opened.

    Returns {"switched_on", "address", "happened", "note", "would_send"}.
    The note is the one that would be due, or, when none is, what one
    would look like after the next update.
    """
    now = current(system)
    state = load_state(path)
    address = config.address() if address is None else address
    switched_on = config.health_note_on() if switched_on is None else switched_on
    outcome = what_happened(state, now)
    already = isinstance(state.get("sent"), dict) and same(state["sent"], now)
    return {
        "switched_on": switched_on,
        "address": address,
        "happened": outcome,
        "first": not isinstance(state.get("seen"), dict),
        "note": note(now, outcome or UPDATED),
        "would_send": bool(outcome and switched_on and address and not already),
    }
