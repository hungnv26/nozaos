"""The providers on offer. Each is shown under its maker's name, as plain
text; there are no logos here and none may be added.

    via "rclone"   rclone signs in and shows the drive as a folder
    via "kde"      KDE's Online Accounts page and its Google Drive support

Google Drive is not opened with rclone: rclone 1.76 says its shared
registration with Google "is being retired and will stop working during
2026", and the only way around that is a registration of one's own, which
is nothing to ask of a person who wants their files.
"""

import os


class Provider:
    def __init__(self, key, maker, product, via="rclone", backend="", remote="", address=""):
        self.key = key  # what --connect takes
        self.maker = maker  # "Microsoft"
        self.product = product  # "OneDrive": also the name of the folder
        self.via = via
        self.backend = backend  # rclone's name for it
        self.remote = remote or key  # the name the first drive of this kind gets
        self.address = address  # where Files shows it, when it is not a folder

    def label(self):
        """"OneDrive (Microsoft)"; the maker is left out when it has the
        same name as the product."""
        return self.product if self.maker == self.product else f"{self.product} ({self.maker})"


ONEDRIVE = Provider("onedrive", "Microsoft", "OneDrive", backend="onedrive")
GOOGLE = Provider("google", "Google", "Google Drive", via="kde", address="gdrive:/")
DROPBOX = Provider("dropbox", "Dropbox", "Dropbox", backend="dropbox")

OFFERED = (ONEDRIVE, GOOGLE, DROPBOX)

# Other words --connect understands.
ALSO = {"drive": "google", "gdrive": "google", "googledrive": "google", "google-drive": "google"}

# For testing without an account: with NOZAOS_CLOUD_STAND_IN set to a
# folder, "--connect try" shows that folder as a drive, through the same
# steps as a real one (rclone's "alias" kind needs no sign-in).
STAND_IN_KEY = "try"


def stand_in():
    folder = os.environ.get("NOZAOS_CLOUD_STAND_IN", "")
    if folder and os.path.isabs(folder) and os.path.isdir(folder):
        return Provider(STAND_IN_KEY, "NozaOS", "Cloud drive test", backend="alias"), ("remote", folder)
    return None, ()


def get(key):
    """The provider of this name, or None."""
    key = (key or "").strip().lower()
    key = ALSO.get(key, key)
    for provider in OFFERED:
        if provider.key == key:
            return provider
    if key == STAND_IN_KEY:
        return stand_in()[0]
    return None


def options(provider):
    """What rclone is told about a new drive of this kind, as it takes
    them: name, value, name, value."""
    if provider.key == STAND_IN_KEY:
        return stand_in()[1]
    return ()
