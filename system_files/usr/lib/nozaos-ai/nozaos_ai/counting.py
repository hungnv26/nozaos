"""How many files a folder holds, said with every plain listing of it.

A model that was given a list of names counted them by reading, and was wrong
by a few. The system counts; the model repeats.
"""

import collections
import os
import re
import shlex
import unicodedata

# One word of a command that the shell takes as it stands: plain, quoted, with
# a backslash before a space, or a mix of these (~/"Tải về", ~/Tải\ về).
_WORD = r"""(?:'[^']*'|"[^"$`\\]*"|\\[ ()&']|[^\s;&|<>$`"'*?\[\]{}()\\])+"""
_QUIET = r"(?:\s*(?:2>\s*/dev/null|2>&1))?\s*"
_LISTING = re.compile(rf"\s*(?:cd\s+(?P<into>{_WORD}){_QUIET}&&\s*)?ls(?P<rest>(?:\s+{_WORD})*){_QUIET}"
                      r"(?:\|\s*(?:head|tail|sort|less|more|cat)\b[^|;&<>$`]*)*")
_SIMPLE = re.compile(rf"\s*{_WORD}(?:\s+{_WORD})*{_QUIET}")
_HOME = re.compile(r"""(?<![^\s"])\$(?:HOME|\{HOME\})(?=[/\s"]|$)""")

# The person's own folders by the names a Vietnamese speaker gives them. On the
# disk they keep their English names in every language.
_FOLDERS = {"tải về": "Downloads", "tải xuống": "Downloads", "tài liệu": "Documents", "hình ảnh": "Pictures", "ảnh": "Pictures",
            "nhạc": "Music", "âm nhạc": "Music", "phim": "Videos", "màn hình nền": "Desktop", "màn hình chính": "Desktop"}
_IN_HOME = re.compile(rf"(?<!\S)~/(?:{_WORD})")


def listed(command, home):
    """(the folder whose listing this command printed, whether hidden files are
    in it), or None. Of "ls A || ls B" that is the first one there is."""
    # Inside double quotes the shell puts the home folder in as well.
    command = _HOME.sub(lambda _found: str(home), command) if re.fullmatch(r"[\w/.-]+", str(home)) else command
    first, *others = command.split("||")
    if not all(_LISTING.fullmatch(other) or _SIMPLE.fullmatch(other) for other in others):
        return None
    for part in (first, *others):
        found = folder_of(part, home)
        if not found or os.path.isdir(found[0]):
            return found
        if "|" in part:
            return None  # "ls A | head" ends well without an A, so B is not listed
    return None


def real_names(command, home):
    """What the model is told when it called a folder by its Vietnamese name
    and there is none of that name."""
    told = {}
    for found in _IN_HOME.findall(command):
        try:
            name = "".join(shlex.split(found))[2:].split("/")[0]
        except ValueError:
            continue
        real = _FOLDERS.get(unicodedata.normalize("NFC", name).lower())
        if real and not os.path.exists(os.path.join(home, name)) and os.path.isdir(os.path.join(home, real)):
            told[name] = real
    return "".join(f"\nThere is no folder ~/{name}. The person means ~/{real}; that is its name on the disk." for name, real in told.items())


def folder_of(command, home):
    """(the folder that this command does nothing but list, whether hidden
    files are asked for), or None."""
    found = _LISTING.fullmatch(command)
    if not found:
        return None
    try:
        words = shlex.split(found["rest"])
        into = shlex.split(found["into"] or "")
    except ValueError:
        return None
    flags = [word for word in words if word.startswith("-")]
    places = [word for word in words if not word.startswith("-")]
    letters = "".join(flag for flag in flags if not flag.startswith("--"))
    # Another folder's files too, or the folder itself and not what is in it.
    if len(places) > 1 or "R" in letters or "d" in letters or any(flag in ("--recursive", "--directory") for flag in flags):
        return None

    def whole(place, base):
        if place == "~" or place.startswith("~/"):
            place = str(home) + place[1:]
        return os.path.normpath(os.path.join(base, place))

    folder = whole(into[0], str(home)) if into else str(home)
    if places:
        folder = whole(places[0], folder)
    return folder, "a" in letters.lower() or "--all" in flags or "--almost-all" in flags


def count(folder, hidden):
    """What the model is told, or "" when it cannot be looked at."""
    files, folders, kinds = 0, 0, collections.Counter()
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.name.startswith(".") and not hidden:
                    continue
                if entry.is_dir():
                    folders += 1
                else:
                    files += 1
                    kinds[os.path.splitext(entry.name)[1].lower() or "no ending"] += 1
    except OSError:
        return ""
    told = f"{files} file{'' if files == 1 else 's'}"
    if len(kinds) > 1:
        most = kinds.most_common(8)
        rest = files - sum(number for _kind, number in most)
        told += " (" + ", ".join([f"{number} {kind}" for kind, number in most] + ([f"{rest} others"] if rest else [])) + ")"
    told += f" and {folders} folder{'' if folders == 1 else 's'}"
    return f"\nCounted by the system: {told}" + (", hidden ones included." if hidden else ".")
