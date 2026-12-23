"""Where this program keeps its files. The unit nozaos-cloud@.service names
the same places with systemd's %E (the config folder) and %C (the cache
folder), so the two have to stay in step.

    ~/.config/nozaos-cloud/rclone.conf   rclone's settings for these drives.
                                         It holds the sign-in tokens: a
                                         secret. Mode 0600, in a folder of
                                         mode 0700, and never read here.
    ~/.config/nozaos-cloud/drives.json   which drives are connected. No
                                         secrets.
    ~/.config/nozaos-cloud/NAME.env      the folder a drive is shown in, for
                                         the unit.
    ~/.cache/nozaos-cloud/NAME/          files rclone has fetched, and files
                                         on their way up.
"""

import os
import pathlib

FOLDER = "nozaos-cloud"


def home():
    return pathlib.Path(os.environ.get("HOME") or os.path.expanduser("~"))


def _base(variable, fallback):
    value = os.environ.get(variable)
    return pathlib.Path(value) if value and os.path.isabs(value) else home() / fallback


def config_folder():
    return _base("XDG_CONFIG_HOME", ".config") / FOLDER


def rclone_conf():
    return config_folder() / "rclone.conf"


def state_file():
    return config_folder() / "drives.json"


def env_file(name):
    return config_folder() / f"{name}.env"


def cache_folder(name=""):
    return _base("XDG_CACHE_HOME", ".cache") / FOLDER / name


def places_file():
    return _base("XDG_DATA_HOME", ".local/share") / "user-places.xbel"


def new_places_file():
    """The sidebar file new accounts get; NOZAOS_CLOUD_SKEL is for tests."""
    return pathlib.Path(os.environ.get("NOZAOS_CLOUD_SKEL") or "/etc/skel/.local/share/user-places.xbel")


def mount_table():
    # NOZAOS_CLOUD_MOUNTS is for tests.
    return os.environ.get("NOZAOS_CLOUD_MOUNTS") or "/proc/self/mountinfo"


def accounts_file():
    """Where KDE's Online Accounts keeps its list of accounts."""
    return _base("XDG_CONFIG_HOME", ".config") / "libaccounts-glib" / "accounts.db"


def keep_private():
    """The config folder, for the person only, and rclone's file in it too.
    Called before and after every rclone command that writes the file."""
    folder = config_folder()
    folder.mkdir(parents=True, exist_ok=True)
    os.chmod(folder, 0o700)
    conf = rclone_conf()
    if not conf.exists():
        # Made here, empty, so that it never exists with wider permissions.
        os.close(os.open(conf, os.O_WRONLY | os.O_CREAT, 0o600))
    os.chmod(conf, 0o600)
