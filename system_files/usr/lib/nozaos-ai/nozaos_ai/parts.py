"""Which parts of a command failed, from what watch.bash wrote down.

A shell gives the result of the last part only. A model that ran
"ls nowhere | tail" was told that all went well, and said so.

Not every part that ends with a number is a failure: grep ends with 1 when
nothing matches, and a program whose reader has had enough (yes | head) is
ended by the system. A part whose errors the command itself throws away was
expected to fail. Those are left out: a wrong alarm would be no better.
"""

import re

# These answer a question with their code: 1 is "no".
ASKS = re.compile(r"(?:\w+=\S*\s+)*(?:\S*/)?(grep|egrep|fgrep|zgrep|rg|ugrep|test|\[|\[\[|let|expr|diff|cmp|which|command|type|hash|"
                  r"pgrep|pkill|killall|pidof|read|false|timeout|rpm|systemctl|locale|getent|mountpoint|xdg-mime|gio)(?=\s|$)|(\(\()")
HIDES = re.compile(r"(2|&)>+\s*/dev/null|>\s*/dev/null\s+2>&1")
# Ended because nobody read on.
UNREAD = 141
MOST = 3


def _failed(command, code):
    if code in (0, UNREAD) or HIDES.search(command):
        return False
    found = ASKS.match(command)
    return not found or code > 1 and (found[1] or "") not in ("systemctl", "timeout", "diff", "cmp")


def _bare(text):
    return re.sub(r"\s+", "", text)


def _read(records):
    """[(kind, codes, part)] of what was written down."""
    read = []
    for record in records:
        kind, _space, rest = record.partition(" ")
        numbers, _tab, part = rest.partition("\t")
        try:
            codes = [int(number) for number in numbers.split()]
        except ValueError:
            continue
        if kind in ("D", "E", "X") and codes:
            read.append((kind, codes, part))
    return read


def failed(records, command, code):
    """[(part, code)] of what failed on the way in `command`, without the last
    part's own result `code`, which is told anyway."""
    read = _read(records)
    whole = _bare(command)
    found, before = [], []
    last = None
    for at, (kind, codes, part) in enumerate(read):
        if kind == "E":
            # In a pipe that fails for an earlier part ("pipefail") the part
            # named is the last one, which did nothing wrong.
            if codes[-1]:
                last = (part, codes[0])
                found.append(last)
            continue
        # The shell keeps the old numbers while a pipe is being started, so
        # between "a" and "b" of "a | b" they are not news.
        started = kind == "D" and before and f"{_bare(before[-1])}|{_bare(part)}" in whole.replace("|&", "|")
        if len(codes) > 1 and len(before) >= len(codes) and not started:
            # The last part of a pipe is its result: an E, where that counts.
            found += list(zip(before[-len(codes):], codes))[:-1]
            before = []
        following = read[at + 1][0] if at + 1 < len(read) else ""
        if kind == "D" and following not in ("E", "X"):
            before = [*before[-20:], part]
    if code and last and found[-1] == last and last[1] == code:
        found.pop()
    told = []
    for part in found:
        if _failed(*part) and part not in told:
            told.append(part)
    return told[:MOST]
