"""A model that runs on this PC itself ("This PC" in Settings > AI).

The program that runs it is Ollama, which is part of NozaOS. It is started
as the person's own service (nozaos-local-ai.service) the first time an
answer is needed, listens on this PC only, and needs no administrator. The
model is not part of NozaOS: it is downloaded when the person presses the
button for it, into their own home folder, and removed the same way.

One model is offered, the one NozaOS's assistant was measured with
(docs/assistant-eval.md), and only on a PC whose graphics card can hold it:
without one, an answer takes minutes.
"""

import http.client
import json
import os
import pathlib
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request

from .i18n import _

PROGRAM = "/usr/bin/ollama"
UNIT = "nozaos-local-ai.service"

MODEL = "qwen3.5:9b"
MODEL_TITLE = "Qwen3.5 9B"
MODEL_BYTES = 6_600_000_000
# The model takes 6 GB of the card with a conversation in it, and the
# desktop needs some too. An 8 GB card reports a little less than 8192.
CARD_MB = 7500
# Room that has to stay free on the disk once the model is there.
SPARE_BYTES = 5_000_000_000

# How much of a conversation the model can hold, in tokens. Ollama's own
# choice for most cards is 4096, which the assistant's rules and tools fill
# almost by themselves.
CONTEXT = 16384
CONTEXT_LARGE = 32768
CARD_MB_LARGE = 11500

START_SECONDS = 15

# Set by service.py: called with True while the PC should not go to sleep by
# itself (a download, or an answer being worked out here), then with False.
awake_hook = None


class LocalError(Exception):
    """The model on this PC cannot be used. The message is for the user."""


def folder():
    """Where the model is kept: apart from the assistant's own data, so that
    it can be left out of a backup."""
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return pathlib.Path(base) / "nozaos-local-ai"


def port():
    """Each account has its own, so that two people signed in at the same
    time do not get each other's."""
    chosen = os.environ.get("NOZAOS_LOCAL_AI_PORT")  # for tests
    return int(chosen) if chosen else 11435 + os.getuid() % 1000


def address():
    return f"http://127.0.0.1:{port()}"


def installed():
    name, tag = MODEL.split(":")
    return (folder() / "manifests" / "registry.ollama.ai" / "library" / name / tag).is_file()


# -- does this PC have what it takes ----------------------------------------

def _output(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _drm():
    return pathlib.Path(os.environ.get("NOZAOS_DRM_DIR") or "/sys/class/drm")


def nvidia_cards():
    """[(name, its own memory in MB)] of the Nvidia cards that have their
    driver."""
    found = []
    for line in _output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]).splitlines():
        name, _comma, memory = line.rpartition(",")
        if name and memory.strip().isdigit():
            found.append((name.strip(), int(memory)))
    return found


def cards():
    """The same for every graphics card, the largest first. A graphics part
    that uses the PC's memory has little or none of its own."""
    found = nvidia_cards()
    for path in _drm().glob("card*/device/mem_info_vram_total"):
        try:
            found.append((_("AMD graphics card"), int(path.read_text()) // 1048576))
        except (OSError, ValueError):
            continue
    return sorted(found, key=lambda card: -card[1])


def _nvidia_without_driver():
    """An Nvidia card in a PC with the standard version of NozaOS."""
    if shutil.which("nvidia-smi"):
        return False
    for path in _drm().glob("card*/device/vendor"):
        try:
            if path.read_text().strip() == "0x10de":
                return True
        except OSError:
            continue
    return False


def free_bytes(place):
    """The room on the disk that `place` is on, or will be on."""
    while not place.exists():
        place = place.parent
    return shutil.disk_usage(place).free


def obstacle(found=None):
    """Why the model cannot be put on this PC, "" when it can."""
    found = cards() if found is None else found
    if not found or found[0][1] < CARD_MB:
        if _nvidia_without_driver():
            return _("This PC has an Nvidia graphics card, but the standard version of NozaOS cannot use it for this. The Nvidia version of NozaOS can.")
        return _("This PC's graphics is not strong enough. A model needs a graphics card with at least 8 GB of its own memory.")
    if free_bytes(folder()) < MODEL_BYTES + SPARE_BYTES:
        return _("There is not enough free disk space. The model needs {size} GB, and some room has to stay free.").format(
            size=f"{MODEL_BYTES / 1e9:.1f}")
    return ""


# -- the program that runs the model -----------------------------------------

def environment():
    """What Ollama is told, on top of the environment it is started in."""
    found = cards()
    large = bool(found) and found[0][1] >= CARD_MB_LARGE
    return {
        "OLLAMA_HOST": f"127.0.0.1:{port()}",
        "OLLAMA_MODELS": str(folder()),
        "OLLAMA_CONTEXT_LENGTH": str(CONTEXT_LARGE if large else CONTEXT),
        "OLLAMA_FLASH_ATTENTION": "1",
        "OLLAMA_KV_CACHE_TYPE": "q8_0",
        "OLLAMA_NUM_PARALLEL": "1",
        "OLLAMA_MAX_LOADED_MODELS": "1",
        # The card's memory is given back after ten quiet minutes.
        "OLLAMA_KEEP_ALIVE": "10m",
        # Only models on this PC, never Ollama's own online ones.
        "OLLAMA_NO_CLOUD": "1",
        # Without this, starting it again throws away half a download.
        "OLLAMA_NOPRUNE": "1",
    }


def serve():
    """Becomes Ollama. This is what the service runs."""
    folder().mkdir(parents=True, exist_ok=True)
    os.execve(PROGRAM, [PROGRAM, "serve"], {**os.environ, **environment()})


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _open(path, body=None, timeout=5):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    return _opener.open(urllib.request.Request(address() + path, data=data, headers={"Content-Type": "application/json"}), timeout=timeout)


def running():
    try:
        with _open("/api/version", timeout=2) as response:
            return "version" in json.loads(response.read())
    except (OSError, ValueError, http.client.HTTPException):
        return False


def ensure_running():
    """Starts the service if it is not there yet and waits until it answers."""
    if running():
        return
    try:
        started = subprocess.run(["systemctl", "--user", "start", UNIT], capture_output=True, timeout=START_SECONDS).returncode == 0
    except (OSError, subprocess.SubprocessError):
        started = False
    deadline = time.monotonic() + START_SECONDS
    while started and time.monotonic() < deadline:
        if running():
            return
        time.sleep(0.2)
    raise LocalError(_("The model on this PC could not be started. Restart the PC and try again."))


def stop():
    """Ends the service; the card's memory is free again."""
    try:
        subprocess.run(["systemctl", "--user", "stop", UNIT], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


def keep_awake(on):
    if awake_hook:
        try:
            awake_hook(bool(on))
        except Exception:  # a PC that may fall asleep is no reason to stop
            pass


# -- getting the model and removing it ----------------------------------------

class Store:
    """The model on the disk: there, not there, or on its way."""

    def __init__(self):
        self.lock = threading.Lock()
        self.busy = False
        self.done = 0
        self.total = MODEL_BYTES
        self.checking = False
        self.problem = ""
        self.cancelled = threading.Event()
        self.thread = None

    def state(self):
        # The download is looked at before the disk: the other way round, one
        # that ends in between would look like no download and no model.
        with self.lock:
            busy = self.busy
            state = {
                "model": MODEL, "title": MODEL_TITLE, "size": MODEL_BYTES,
                "downloading": busy, "checking": self.checking,
                "percent": min(99, int(100 * self.done / self.total)) if busy and self.total else 0,
                "problem": self.problem,
            }
        there = installed()
        found = cards()
        # Half a download has already taken its room on the disk.
        why = "" if there or busy else obstacle(found)
        return {**state, "installed": there and not busy, "possible": not why, "obstacle": why,
                "card": found[0][0] if found else ""}

    def download(self, when_done):
        """Starts the download and returns at once: (started, message).
        when_done() is called once the model is there."""
        if installed():
            when_done()
            return True, _("The model is on this PC.")
        why = obstacle()
        if why:
            return False, why
        with self.lock:
            if self.busy:
                return True, _("The model is being downloaded.")
            self.busy, self.done, self.total, self.checking, self.problem = True, 0, MODEL_BYTES, False, ""
            self.cancelled.clear()
        self.thread = threading.Thread(target=self._fetch, args=(when_done,), daemon=True)
        self.thread.start()
        return True, _("The model is being downloaded.")

    def _fetch(self, when_done):
        problem = ""
        keep_awake(True)
        try:
            ensure_running()
            self._pull()
            if not self.cancelled.is_set() and not installed():
                raise LocalError(_("The download did not finish. Try again."))
        except LocalError as error:
            problem = str(error)
        except (OSError, ValueError, http.client.HTTPException):
            problem = _("The download stopped. Check the internet connection and try again; it carries on where it was.")
        finally:
            keep_awake(False)
        if self.cancelled.is_set():
            # The person changed their mind: nothing half-done stays behind.
            problem = ""
            stop()
            shutil.rmtree(folder(), ignore_errors=True)
        elif not problem:
            try:
                when_done()
            except Exception:
                problem = _("The model is on this PC, but it could not be chosen. Choose This PC and press Save.")
        with self.lock:
            self.busy, self.checking, self.problem = False, False, problem

    def _pull(self):
        layers = {}
        # A minute with nothing at all means that the connection is gone.
        with _open("/api/pull", {"model": MODEL, "stream": True}, timeout=60) as response:
            for raw in response:
                if self.cancelled.is_set():
                    return
                if not raw.strip():
                    continue
                step = json.loads(raw)
                if step.get("error"):
                    raise OSError(str(step["error"]))
                with self.lock:
                    if step.get("digest") and step.get("total"):
                        layers[step["digest"]] = (int(step.get("completed") or 0), int(step["total"]))
                        self.done = max(self.done, sum(done for done, _total in layers.values()))
                        self.total = max(MODEL_BYTES, sum(total for _done, total in layers.values()))
                    self.checking = "verifying" in str(step.get("status", ""))

    def cancel(self):
        self.cancelled.set()
        thread = self.thread
        if thread:
            thread.join(10)
        return True, _("The download was stopped.")

    def remove(self):
        with self.lock:
            if self.busy:
                return False, _("The model is being downloaded.")
        stop()
        shutil.rmtree(folder(), ignore_errors=True)
        if installed():
            return False, _("The model could not be removed.")
        with self.lock:
            self.problem = ""
        return True, _("The model was removed from this PC.")
