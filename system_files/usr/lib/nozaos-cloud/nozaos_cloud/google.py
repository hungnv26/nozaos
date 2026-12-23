"""Google Drive, through KDE.

NozaOS has KDE's Online Accounts page and KDE's support for Google Drive
in Files. The person adds their Google account on that page (the sign-in
is Google's own, in a window KDE opens) and Files then shows the drive at
the address gdrive:/ . This program opens the page and puts "Google Drive"
in the sidebar; it does not sign in and keeps nothing.

Why not rclone, as for the others: see providers.py.
"""

from . import where

SETTINGS_PAGE = ["kcmshell6", "kcm_kaccounts"]
ADDRESS = "gdrive:/"


def accounts():
    """How many Google accounts Online Accounts has switched on, or None
    when that cannot be told. Only counted: no names are read."""
    path = where.accounts_file()
    if not path.is_file():
        return 0
    try:
        import sqlite3

        opened = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)
        try:
            row = opened.execute("SELECT COUNT(*) FROM Accounts WHERE provider = 'google' AND enabled = 1").fetchone()
        finally:
            opened.close()
        return int(row[0])
    except Exception:  # no sqlite, a locked or changed file: not known
        return None


def open_settings(tools):
    return tools.start(SETTINGS_PAGE)
