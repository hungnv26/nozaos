"""Bring files from Windows: copies a person's files and bookmarks from an
old Windows drive into their NozaOS account.

The Windows drive is only ever read. Where this program mounts it, it mounts
it read-only; where it was mounted already, files on it are only opened for
reading. Nothing here deletes, renames or writes on that drive, and nothing
here needs a password.

    drives.py     finding Windows drives, mounting them read-only
    windows.py    the people on a drive and what each has to copy
    bookmarks.py  Chrome, Edge and Firefox bookmarks into one HTML file
    copying.py    the copy itself: never overwrites, can be run again
    job.py        the whole job from a drive to a summary, and its log
    cli.py        the command: --list, --copy, --dry-run
    screens.py    the step-by-step windows (kdialog)
    i18n.py       the texts in the desktop's language
"""
