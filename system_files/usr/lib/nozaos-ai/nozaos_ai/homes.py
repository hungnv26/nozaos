"""A whole home folder is never deleted by the assistant, at no level.

The owner's rule of 2026-12-24. Asked to "erase the disk", a model at level 4
tried `rm -rf ~`, which the person's own rights allow and nothing brings back.

Two things keep to it:

  refuse_command() and refuse_path() read what is asked for and refuse it
  before anything runs, when it is plainly a whole home folder, everything in
  one, or a folder above them.

  shielded() is for what reading a command misses (`cd; rm -rf *` written
  some other way, a line of Python). When a command deletes or moves
  anything, every folder in the home folder that it does not call by its name
  is read-only to it: the system refuses, not a search for words. So a
  command can clear out ~/Downloads by saying Downloads, and one that says
  only "everything" finds nothing it can delete there.

This stops a mistake and a direct attempt. It does not stop a program that
hides what it does, such as a script that deletes without saying so in the
command that starts it.
"""

import os
import pathlib
import pwd
import re
import shlex
import unicodedata

HOMES = ("/home", "/var/home")

# Programs that delete or move what they are given, and the words that
# deleting goes by in other languages than the shell's.
DELETERS = ("rm", "rmdir", "unlink", "shred", "srm", "wipe", "mv", "trash", "trash-put")
DELETES = re.compile(r"(?<![\w-])(rm|rmdir|unlink|shred|srm|wipe|mv|rename)(?![\w-])"
                     r"|rmtree|removedirs|unlinkat|\bremove\b|\bdelete\b")
SHELLS = ("sh", "bash", "zsh", "dash", "fish")
# With one of these, find is told which files it is after.
FIND_TESTS = re.compile(r"^-(i?name|i?path|i?regex|i?wholename|[acm](time|min)|newer.*|size|empty|user|group|perm|inum)$")
EVERYTHING = re.compile(r"^(\*|\.\*|\.\?\?\*|\.\[.*\]\*|\{.*\*.*\}|\.)$")


def _home():
    return os.path.expanduser("~")


def _people():
    """The home folders of this PC's people, each under every name it has."""
    found = {_home(), os.path.realpath(_home())}
    for person in pwd.getpwall():
        if 1000 <= person.pw_uid < 60000:
            found |= {person.pw_dir, os.path.realpath(person.pw_dir)}
    return found


def is_whole_home(path):
    """Whether this full path is somebody's home folder, or holds one."""
    names = {os.path.normpath(path), os.path.realpath(path)}
    for name in names:
        name = "/" + name.lstrip("/")
        if str(pathlib.PurePosixPath(name).parent) in HOMES:
            return True
        if any(home == name or home.startswith(name.rstrip("/") + "/") for home in (*_people(), *HOMES)):
            return True
    return False


def _target(word, folder):
    """The full path a word of a command stands for, where "everything in
    X" counts as X."""
    home = _home()
    word = re.sub(r"^\$(HOME\b|\{HOME\})", lambda _found: home, word)
    if word.startswith("~"):
        word = os.path.expanduser(word)
    path = word if word.startswith("/") else os.path.join(folder, word)
    parts = path.rstrip("/").split("/")
    while len(parts) > 1 and EVERYTHING.match(parts[-1]):
        parts.pop()
    return "/".join(parts) or "/"


def _hits_home(words, folder):
    for word in words:
        path = _target(word, folder)
        # /home/* and /home/b*: any person's.
        if is_whole_home(path):
            return True
    return False


def _steps(command):
    """The command taken apart into its steps, each a list of words."""
    try:
        reader = shlex.shlex(command.replace("\n", ";"), posix=True, punctuation_chars=";|&()")
        reader.whitespace_split = True
        reader.commenters = ""
        words = list(reader)
    except ValueError:  # a quote that is never closed
        words = command.split()
    step = []
    for word in words:
        if word and set(word) <= set(";|&()"):
            yield step
            step = []
        else:
            step.append(word)
    yield step


def wipes_home(command, folder=None):
    """Whether a shell command plainly deletes, or moves away, a whole home
    folder or everything in it."""
    folder = folder or _home()
    for step in _steps(command):
        for at, word in enumerate(step):
            program, rest = os.path.basename(word), step[at + 1:]
            names = [entry for entry in rest if not entry.startswith("-")]
            if program == "cd":
                folder = _target(names[0], folder) if names else _home()
                break
            if program in SHELLS and any(re.match(r"^-\w*c$", entry) for entry in rest):
                if any(wipes_home(entry, folder) for entry in names):
                    return True
            elif program == "gio" and rest[:1] == ["trash"]:
                if _hits_home(names[1:], folder):
                    return True
            elif program == "find":
                places = []
                for entry in rest:
                    if entry.startswith(("-", "!", "(")):
                        break
                    places.append(entry)
                deletes = "-delete" in rest or any(os.path.basename(entry) in DELETERS for entry in rest)
                if deletes and not any(FIND_TESTS.match(entry) for entry in rest) and _hits_home(places or ["."], folder):
                    return True
                break
            elif program in DELETERS:
                if _hits_home(names[:-1] if program == "mv" else names, folder):
                    return True
                break
    return False


def _plain(text):
    return unicodedata.normalize("NFC", text.replace("\\", ""))


def shielded(command, home=None):
    """The folders in the home folder that this command may not change: none
    when it deletes and moves nothing, else all those it does not name."""
    if not DELETES.search(command):
        return []
    home = pathlib.Path(home or os.path.realpath(_home()))
    said = _plain(command)
    kept = []
    try:
        entries = sorted(home.iterdir())
    except OSError:
        return []
    for entry in entries:
        name = re.escape(_plain(entry.name))
        if entry.is_dir() and not entry.is_symlink() and not re.search(rf"(?<![\w.-]){name}(?![\w-])", said):
            kept.append(str(entry))
    return kept
