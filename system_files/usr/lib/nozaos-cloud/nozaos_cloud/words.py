"""What went wrong, in plain words.

rclone and systemd say it in their own words ("couldn't fetch token:
invalid_grant", "dial tcp: lookup graph.microsoft.com: no such host").
classify() turns such text into one of a few problems, and text() gives
the sentence a person reads for it.
"""

import re

from .i18n import _

NO_NETWORK = "no-network"
SIGN_IN = "sign-in-expired"
GONE = "sign-in-missing"
REFUSED = "not-allowed"
WAITING = "another-sign-in"
NOT_EMPTY = "folder-not-empty"
MISSING = "part-missing"
SLOW = "slowed-down"
NO_DRIVE = "no-drive"
OTHER = "other"

# Looked for in this order, in lower case. A sign-in that failed because
# there was no network says both "couldn't fetch token" and "no such host":
# the network comes first.
SIGNS = (
    (WAITING, ("address already in use",)),
    (MISSING, ("executable file not found", "fusermount: no such file", "fuse: device not found",
               "fusermount3: no such file", "failed to mount fuse fs: fusermount: exec")),
    (REFUSED, ("access_denied", "consent_required", "interaction_required", "admin approval",
               "aadsts65001", "aadsts90094")),
    (NO_NETWORK, ("no such host", "network is unreachable", "no route to host", "i/o timeout",
                  "tls handshake timeout", "temporary failure in name resolution",
                  "connection reset by peer", "connection refused", "server misbehaving",
                  "context deadline exceeded", "dial tcp")),
    (GONE, ("didn't find section in config file", "couldn't find type field", "empty token found",
            "config file not found")),
    (SIGN_IN, ("invalid_grant", "couldn't fetch token", "token expired", "expired_access_token",
               "invalid_access_token", "invalidauthenticationtoken", "unauthenticated",
               "401 unauthorized", "failed to refresh token", "aadsts", "config reconnect")),
    (NOT_EMPTY, ("is not empty",)),
    (SLOW, ("too many requests", "too_many_requests", "too_many_write_operations", "activitylimitreached",
            "throttl", "rate limit", "429 ")),
    (NO_DRIVE, ("no drives found",)),
)

# Lines that are not about a fault even when they hold one of the words
# above: what the unit's clean-up steps print.
NOISE = re.compile(r"^fusermount3?: (entry for|failed to unmount) ")


def classify(text):
    """One of the problems above for what a program said, OTHER when
    nothing in it is recognised, "" when it said nothing."""
    lines = [line for line in (text or "").splitlines() if line.strip() and not NOISE.match(line.strip())]
    if not lines:
        return ""
    lowered = "\n".join(lines).lower()
    for problem, signs in SIGNS:
        if any(sign in lowered for sign in signs):
            return problem
    return OTHER


def latest(lines):
    """The newest problem in a unit's log lines (oldest first): the last
    line that names one. "" when no line reports a fault at all.

    Only what came after the drive last worked, or was last turned off,
    counts: systemd writes "Started …" and "Stopped …" then, and a fault
    from before that is over.
    """
    lines = list(lines)
    for index in range(len(lines) - 1, -1, -1):
        if lines[index].startswith(("Started ", "Stopped ")):
            lines = lines[index + 1:]
            break
    fault = ""
    for line in reversed(lines):
        problem = classify(line)
        if problem and problem != OTHER:
            return problem
        if problem == OTHER and re.search(r"\b(CRITICAL|ERROR|Fatal error|Failed)\b", line):
            fault = OTHER
    return fault


def text(problem, title="", folder="", maker=""):
    """The sentence for a problem. title is the drive's name ("OneDrive"),
    folder where it is shown, maker who runs it ("Microsoft")."""
    if problem == NO_NETWORK:
        return _("There is no connection to the internet. The drive comes back by itself when there is one.")
    if problem == SIGN_IN:
        return _("The sign-in has expired. Choose “Connect again”.")
    if problem == GONE:
        return _("The sign-in for this drive is no longer on this PC. Disconnect it, then connect it again.")
    if problem == REFUSED:
        return _("The sign-in was not finished, or access was not allowed. With an account from work or school, "
                 "the organisation may have to allow it first.")
    if problem == WAITING:
        return _("Another sign-in is still waiting. Finish it or close it, then try again.")
    if problem == NOT_EMPTY:
        return _("The folder {folder} holds files that are only on this PC. Move them somewhere else, then turn "
                 "the drive on again.").format(folder=folder)
    if problem == MISSING:
        return _("A part of NozaOS that cloud drives need (rclone) is missing. Update NozaOS, then try again.")
    if problem == SLOW:
        return _("{maker} is slowing this connection down for now. It carries on by itself.").format(
            maker=maker or title)
    if problem == NO_DRIVE:
        return _("No drive was found in this account.")
    return _("The drive could not be opened.")
