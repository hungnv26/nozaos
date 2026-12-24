"""What the AI core's unit tests share.

Importing this module is the first thing every test file does. It points the
folders the core writes to (settings, history, skills) at a throwaway place
and blanks the API key, so that no test can read or change the settings,
the conversations or the password store of whoever runs it. It also keeps
the core's texts in English, which is what the tests compare with. CoreTestCase then
gives each single test a fresh folder of its own.

Run the tests from the top of the repo:

    PYTHONPATH=system_files/usr/lib/nozaos-ai python3 -m unittest discover -s tests/ai -v
"""

import atexit
import json
import os
import pathlib
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]


def safe_environment(home):
    """The environment that keeps the core inside the folder `home`."""
    home = pathlib.Path(home)
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        # An empty key overrides the password store: keys.get() never opens it.
        "NOZAOS_AI_KEY": "",
        # Instead of /usr/share/nozaos/skills, which exists on a real NozaOS.
        "NOZAOS_SKILLS_DIR": str(home / "system-skills"),
        # Instead of /usr/share/locale: with no translations to find, the
        # core's texts are English whatever language the desktop of whoever
        # runs the tests is in. test_i18n.py tries the other languages.
        "NOZAOS_LOCALE_DIR": str(home / "no-translations"),
        # The level of control is read from here, not from the real PC's
        # /etc/nozaos-ai/level. Empty means the default, level 2.
        "NOZAOS_AI_LEVEL_DIR": str(home / "level"),
    }


# From the moment of import, before any test has run its own setUp, so that
# code run while a test file is being loaded is covered as well.
_first_home = tempfile.mkdtemp(prefix="nozaos-ai-tests-")
atexit.register(shutil.rmtree, _first_home, ignore_errors=True)
os.environ.update(safe_environment(_first_home))


class CoreTestCase(unittest.TestCase):
    """A test with a home folder of its own, removed afterwards."""

    def setUp(self):
        self.home = pathlib.Path(tempfile.mkdtemp(prefix="nozaos-ai-test-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        # patch.dict puts the environment back as it was, including anything
        # the test itself sets or removes.
        environment = mock.patch.dict(os.environ, safe_environment(self.home))
        environment.start()
        self.addCleanup(environment.stop)
        self.config_folder = self.home / ".config" / "nozaos-ai"
        self.data_folder = self.home / ".local" / "share" / "nozaos-ai"

    def fake_commands(self, scripts):
        """Puts stand-ins for system commands first on the PATH.

        `scripts` maps a command name to the body of a shell script. This is
        how a check-up is shown a network, a crash list or an update status
        that the machine running the tests does not have.
        """
        folder = self.home / "fake-bin"
        folder.mkdir(exist_ok=True)
        for name, body in scripts.items():
            path = folder / name
            path.write_text("#!/bin/sh\n" + body + "\n")
            path.chmod(0o755)
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
        return folder


def set_level(level):
    """Puts the level of control where the core reads it, as the system's
    own helper would after the person's password."""
    folder = pathlib.Path(os.environ["NOZAOS_AI_LEVEL_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    (folder / str(os.getuid())).write_text(f"{level}\n")


def free_port():
    """A port nothing listens on right now."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def fetch(url, body=None, headers=None, method=None):
    """One plain web request: returns (status, the answer's bytes).

    A dict as body is sent as JSON. An error status is returned, not raised.
    """
    headers = dict(headers or {})
    if isinstance(body, dict):
        body = json.dumps(body).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.read()


def start_script(test, command, port, environment=None):
    """Runs a server script until the test ends; returns once it listens on `port`."""
    process = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        env={**os.environ, **(environment or {})},
    )

    def stop():
        process.terminate()
        process.wait(timeout=10)
        process.stderr.close()

    test.addCleanup(stop)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"{command[-3:]} stopped at once: {process.stderr.read().decode()}")
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return process
        except OSError:
            time.sleep(0.05)
    raise AssertionError(f"{command[-3:]} did not start listening on port {port}")
