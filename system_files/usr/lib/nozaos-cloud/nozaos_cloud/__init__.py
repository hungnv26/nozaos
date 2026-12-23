"""Cloud drives: a person's OneDrive, Dropbox or Google Drive as a folder in
the sidebar of Files.

OneDrive and Dropbox are opened with rclone, a free program: rclone shows
the provider's own sign-in page in the browser, keeps the token it is given
in a file only the person can read, and shows the drive as a folder
(~/OneDrive, ~/Dropbox) through a systemd user unit, nozaos-cloud@.service.
Google Drive goes through KDE's own Online Accounts page and its Google
Drive support instead, because rclone's shared registration with Google is
being withdrawn (rclone 1.76 says so when asked to use it).

Nothing here asks for, sees, stores or prints a password, and nothing here
deletes anything in the cloud.

    providers.py  the three providers, by their makers' names
    where.py      where this program keeps its files
    tools.py      running rclone, systemctl and the others; --dry-run
    signin.py     rclone's sign-in, question by question
    words.py      what went wrong, in plain words
    places.py     the entry in the sidebar of Files
    google.py     KDE's Online Accounts, for Google Drive
    drives.py     connect, turn on and off, disconnect, and the list
    cli.py        the command: --list, --connect, --disconnect, --dry-run
    screens.py    the windows (kdialog)
    i18n.py       the texts in the desktop's language

How it works, its limits and how to remove everything: docs/cloud-drives.md
"""
