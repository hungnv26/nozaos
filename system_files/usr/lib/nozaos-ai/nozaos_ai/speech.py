"""Talking to the assistant: hold a button, speak, let go.

Only the version of NozaOS for Nvidia graphics cards has this, and only on a
card that can also hold the model of "This PC" (local.py); everywhere else
nothing of it is shown. What is said is recorded only while the button or its
key is held, is kept in memory and never written to the disk, and is turned
into words on this PC by whisper.cpp, which is part of that version. What it
needs for that, and the voice that reads Vietnamese answers, are downloaded
when the person presses the button for it in Settings > AI.
"""

import array
import hashlib
import http.client
import io
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
import wave

from . import local
from .i18n import _

PROGRAM = "/usr/libexec/nozaos-speech/whisper-server"
VOICE_FOLDER = "/usr/lib/nozaos-speech"
UNIT = "nozaos-speech.service"

# (file, address, size, SHA-256). The addresses name one exact version each.
HEARING = "ggml-large-v3-turbo.bin"
VOICE = "vi_VN-vais1000-medium.onnx"
_VOICES = "https://huggingface.co/rhasspy/piper-voices/resolve/6992629d6fdfcf57cbf19cae34e747a532a390f6/vi/vi_VN/vais1000/medium/"
FILES = (
    (HEARING, "https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/" + HEARING,
     1_624_555_275, "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69"),
    (VOICE, _VOICES + VOICE, 63_221_984, "0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471"),
    (VOICE + ".json", _VOICES + VOICE + ".json", 6_197, "19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a"),
)
TOTAL_BYTES = sum(size for _name, _url, size, _sum in FILES)

# Hearing takes 2 GB of the card. A smaller card than this cannot hold it
# beside the model of "This PC", so there they take turns.
CARD_MB_BOTH = 11500

RATE = 16000
LONGEST_SECONDS = 60
SHORTEST_SECONDS = 0.4
# People let go of the button while the last word is still coming.
TAIL_SECONDS = 0.25
# A Bluetooth headset sends nothing but zeros for about a second, until its
# microphone is on. Nobody is told "Listening" before that. One that is muted
# sends zeros for ever, so there is an end to the waiting.
READY_SECONDS = 2
IDLE_SECONDS = 600
# The loudest moment of a recording in which nobody spoke, or whose
# microphone is not plugged in, stays below this (1 is as loud as it gets).
QUIET = 0.006

# A sentence with a word the recogniser gives less than this (of 1) waits for
# the person. Measured 2026-12-29, 100 recordings, clear, noisy, thin or cut
# short: that held back 1 of the 60 heard right and 8 of the 40 heard wrong,
# among them all 5 it had made up. At 0.2 it was 3 and 15, and a right one was
# held back on the first try at a real PC; the button is there for the rest.
UNSURE = 0.1

# Everyday words of a PC, which the recogniser otherwise takes for others.
# Measured 2026-12-28: words right in Vietnamese went up to 95 of 100.
HINTS_VI = ("Lệnh cho máy tính: cài đặt, ổ đĩa, âm lượng, giao diện tối, giao diện sáng, thư mục, tệp, màn hình nền, "
            "thùng rác, trình duyệt Firefox, trình phát video VLC, Wi-Fi, Bluetooth, máy in, cập nhật.")

# Measured 2026-12-29, 18 sentences: wrong words went from 15 to 9 of 107 with
# the sound of a headset, from 10 to 6 with noise, and stayed at 0 in clear
# speech.
HINTS_EN = ("Commands for a PC: Settings, Wi-Fi, Bluetooth, volume, dark mode, light mode, Night Light, the look, wallpaper, "
            "desktop, folder, file, Recycle Bin, Firefox, VLC, printer, update.")

# Whisper learned from videos: given noise or silence it writes what videos
# say at their end. A whole recording that comes out as one of these is not
# something a person said to their PC.
_INVENTED = re.compile(
    r"subscribe|đăng ký kênh|theo dõi kênh|ghiền mì gõ|cảm ơn các bạn đã (theo dõi|xem|lắng nghe)|hẹn gặp lại các bạn"
    r"|thank(s| you)( so much| very much)? for watching|see you in the next video|amara\.org|^(you|bye|thank you)$", re.IGNORECASE)


class SpeechError(Exception):
    """Could not listen, hear or speak. The message is for the user."""


# -- does this PC have it ------------------------------------------------------

def folder():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return pathlib.Path(base) / "nozaos-speech"


def port():
    chosen = os.environ.get("NOZAOS_SPEECH_PORT")  # for tests
    return int(chosen) if chosen else 12435 + os.getuid() % 1000


def _card():
    """The memory of the largest Nvidia card, in MB."""
    return max((memory for name, memory in local.nvidia_cards()), default=0)


def offered():
    """Whether this PC can have it at all. Where it cannot, nothing about it
    is shown."""
    return os.access(PROGRAM, os.X_OK) and _card() >= local.CARD_MB


def installed():
    return all((folder() / name).is_file() for name, _url, _size, _sum in FILES)


# -- the program that hears ------------------------------------------------------

def serve():
    """Becomes the recogniser. This is what the service runs."""
    os.execv(PROGRAM, [
        PROGRAM, "--host", "127.0.0.1", "--port", str(port()), "--model", str(folder() / HEARING),
        "--threads", "4", "--flash-attn", "--suppress-nst"])


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def running():
    try:
        with _opener.open(f"http://127.0.0.1:{port()}/health", timeout=2) as response:
            return response.status == 200
    except (OSError, http.client.HTTPException):
        return False


def _systemctl(step):
    try:
        return subprocess.run(["systemctl", "--user", step, UNIT], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def ensure_running():
    if running():
        return
    if _card() < CARD_MB_BOTH:
        # Makes room first: the other model comes back with the next question.
        local.stop()
    started = _systemctl("start")
    deadline = time.monotonic() + 15
    while started and time.monotonic() < deadline:
        if running():
            return
        time.sleep(0.1)
    raise SpeechError(_("Listening could not be started. Restart the PC and try again."))


def stop():
    _systemctl("stop")


def _ask(sound, language, hints=""):
    fields = {"language": language, "response_format": "verbose_json", "temperature": "0"}
    if hints:
        fields.update({"prompt": hints, "beam_size": "5"})
    edge = uuid.uuid4().hex
    body = b"".join(f'--{edge}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode() for name, value in fields.items())
    body += (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="speech.wav"\r\n'
             "Content-Type: audio/wav\r\n\r\n").encode() + sound + f"\r\n--{edge}--\r\n".encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port()}/inference", body, {"Content-Type": f"multipart/form-data; boundary={edge}"})
    with _opener.open(request, timeout=20) as response:
        return json.loads(response.read())


def _language(answer):
    found = str(answer.get("detected_language") or answer.get("language") or "").lower()
    return {"english": "en", "vietnamese": "vi"}.get(found, found)


def loudest(samples):
    """How loud the loudest 30 milliseconds are, from 0 to 1."""
    step = RATE * 30 // 1000
    top = 0.0
    for start in range(0, len(samples) - step + 1, step):
        part = samples[start:start + step]
        middle = sum(part) / step  # some microphones are off centre
        top = max(top, math.sqrt(sum((value - middle) ** 2 for value in part) / step) / 32768)
    return top


def _as_wav(samples):
    """The recording as the recogniser likes it: loud enough, and with a
    little silence around it. Without the silence at the start the first word
    of a short sentence is lost."""
    peak = max((abs(value) for value in samples), default=0)
    gain = min(20.0, 0.7 * 32767 / peak) if peak else 1.0
    loud = array.array("h", (max(-32768, min(32767, round(value * gain))) for value in samples))
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(bytes(2 * RATE * 6 // 10) + loud.tobytes() + bytes(2 * RATE // 2))
    return out.getvalue()


def certain(answer):
    """Whether the recogniser was sure of every word. Words it is not sure of
    are not sent by themselves; the person sees them first."""
    likely = [word.get("probability") for part in answer.get("segments") or [] for word in part.get("words") or []]
    return min((value for value in likely if isinstance(value, (int, float))), default=1) >= UNSURE


def believable(text, seconds):
    """False for what the recogniser makes up out of noise."""
    plain = text.strip(" .!?…\"'-–[]()♪").strip()
    if not any(letter.isalnum() for letter in plain) or _INVENTED.search(plain):
        return False
    # Nobody says more than some 30 letters in a second.
    return len(plain) <= 15 + 30 * seconds


def hear(samples, preferred="en"):
    """What was said: (text, language, whether it is certain)."""
    seconds = len(samples) / RATE
    if seconds < SHORTEST_SECONDS:
        raise SpeechError(_("That was too short. Hold the button while you speak, and let go when you have finished."))
    if loudest(samples) < QUIET:
        raise SpeechError(_("No sound came from the microphone. Check that it is plugged in and not muted."))
    ensure_running()
    sound = _as_wav(samples)
    try:
        answer = _ask(sound, "auto")
        language = _language(answer)
        if language not in ("en", "vi"):
            # A word or two can sound like any language; it is one of the
            # two NozaOS speaks.
            language = preferred
        answer = _ask(sound, language, HINTS_VI if language == "vi" else HINTS_EN)
    except (OSError, ValueError, http.client.HTTPException) as error:
        raise SpeechError(_("The words could not be made out. Try again.")) from error
    text = " ".join(unicodedata.normalize("NFC", str(answer.get("text", ""))).split())
    if not believable(text, seconds):
        raise SpeechError(_("Nothing was understood. Try again, a little closer to the microphone."))
    return text, language, certain(answer)


# -- the microphone -------------------------------------------------------------

def microphone():
    """The name of a Bluetooth or USB microphone, as in Settings > Sound; ""
    for the PC's own sockets, whose names say nothing to people."""
    try:
        found = subprocess.run(["wpctl", "inspect", "@DEFAULT_AUDIO_SOURCE@"], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    values = dict(re.findall(r'^[\s*]*([\w.-]+) = "(.*)"$', found, re.MULTILINE))
    if not re.match(r"bluez_|alsa_input\.usb", values.get("node.name", "")):
        return ""
    return values.get("node.description", "")


class Recorder:
    """Records from the microphone chosen in Settings > Sound, into memory."""

    def __init__(self):
        self.sound = bytearray()
        self.arrived = 0  # bytes, the zeros too
        self.ready = threading.Event()  # real sound arrives
        try:
            self.program = subprocess.Popen(
                ["pw-record", "--rate", str(RATE), "--channels", "1", "--format", "s16", "--raw", "--latency", "30ms",
                 "--properties", '{ application.name = "NozaOS Assistant" }', "-"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError as error:
            raise SpeechError(_("The microphone could not be used.")) from error
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()
        # Without a microphone it ends by itself, at once.
        try:
            self.program.wait(0.3)
        except subprocess.TimeoutExpired:
            return
        self.thread.join(1)
        if self.arrived:
            return
        raise SpeechError(_("No microphone was found. Plug one in and try again."))

    def _read(self):
        most = 2 * RATE * LONGEST_SECONDS
        while chunk := self.program.stdout.read1(65536):
            self.arrived += len(chunk)
            if self.arrived > most:
                self.program.terminate()
            if not self.ready.is_set():
                chunk = chunk.lstrip(b"\0")
                if not chunk:
                    continue
                if len(chunk) % 2:  # half of the first value was a zero
                    chunk = b"\0" + chunk
                self.ready.set()
            if len(self.sound) < most:
                self.sound += chunk

    def finish(self):
        if self.program.poll() and not self.arrived:
            raise SpeechError(_("No microphone was found. Plug one in and try again."))
        self.program.terminate()
        try:
            self.program.wait(3)
        except subprocess.TimeoutExpired:
            self.program.kill()
        self.thread.join(3)
        return array.array("h", bytes(self.sound[:len(self.sound) // 2 * 2]))


# -- reading an answer aloud --------------------------------------------------------

_VIETNAMESE = re.compile(r"[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]", re.IGNORECASE)


def sayable(text, longest=700):
    """The words of an answer without its signs, tables and program text."""
    text = re.sub(r"```.*?(```|$)", " ", text, flags=re.DOTALL)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    lines = []
    for line in text.splitlines():
        if line.count("|") >= 2:
            continue
        line = re.sub(r"^\s*(#+|[-*+]|>|\d+[.)])\s+", "", line)
        line = re.sub(r"[*_`~#]+", "", line).strip()
        if line:
            lines.append(line if line[-1] in ".!?:;,…" else line + ".")
    text = " ".join(lines)
    if _VIETNAMESE.search(text):  # the voice stumbles over the letters
        for short, spoken in (("GB", "gi ga bai"), ("MB", "mê ga bai"), ("TB", "tê ra bai")):
            text = re.sub(rf"(?<=\d)\s*{short}\b", f" {spoken}", text)
    if len(text) > longest:
        cut = max(text.rfind(end, 0, longest) for end in (". ", "! ", "? "))
        text = text[:cut + 1] if cut > 0 else text[:longest]
    return text


class Voice:
    """Reads one text at a time; a new one, or stop(), ends the one before."""

    def __init__(self):
        self.lock = threading.Lock()
        self.programs = []
        self.turn = 0

    def say(self, text, when_changed=lambda on: None):
        text = sayable(text)
        if not text:
            return False
        self.stop()
        with self.lock:
            self.turn += 1
            turn = self.turn
        threading.Thread(target=self._say, args=(text, turn, when_changed), daemon=True).start()
        return True

    @staticmethod
    def _commands(text):
        if _VIETNAMESE.search(text) and (folder() / VOICE).is_file():
            return ["/usr/bin/python3", "-m", "nozaos_ai.piper_say", str(folder() / VOICE)], ["--raw", "--rate", "22050", "--channels", "1", "--format", "s16"]
        voice = "vi" if _VIETNAMESE.search(text) else "en-us"
        return ["espeak-ng", "-v", voice, "-s", "155", "--stdin", "--stdout"], []

    def _say(self, text, turn, when_changed):
        maker, kind = self._commands(text)
        where = {**os.environ, "PYTHONPATH": f"{pathlib.Path(__file__).parent.parent}:{VOICE_FOLDER}"}
        try:
            with self.lock:
                if turn != self.turn:
                    return
                speak = subprocess.Popen(maker, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=where)
                play = subprocess.Popen(["pw-play", *kind, "-"], stdin=speak.stdout, stderr=subprocess.DEVNULL)
                speak.stdout.close()
                self.programs = [speak, play]
            when_changed(True)
            try:
                speak.stdin.write(text.encode("utf-8"))
                speak.stdin.close()
            except OSError:
                pass  # it was stopped
            speak.wait(120)
            play.wait(180)
        except (OSError, subprocess.SubprocessError):
            self.stop()
        finally:
            if turn == self.turn:
                when_changed(False)

    def stop(self):
        with self.lock:
            programs, self.programs = self.programs, []
        for program in programs:
            if program.poll() is None:
                program.terminate()


# -- getting what it needs ------------------------------------------------------------

class Store:
    """The files on the disk: there, not there, or on their way."""

    def __init__(self):
        self.lock = threading.Lock()
        self.busy = False
        self.done = 0
        self.problem = ""
        self.cancelled = threading.Event()
        self.thread = None

    def state(self):
        with self.lock:
            busy = self.busy
            state = {"size": TOTAL_BYTES, "downloading": busy, "problem": self.problem,
                     "percent": min(99, int(100 * self.done / TOTAL_BYTES)) if busy else 0}
        there = offered()
        return {**state, "offered": there, "installed": there and not busy and installed()}

    def download(self):
        if not offered():
            return False, _("This PC cannot do that.")
        if installed():
            return True, _("You can talk to the assistant now.")
        if local.free_bytes(folder()) < TOTAL_BYTES + local.SPARE_BYTES:
            return False, _("There is not enough free disk space. This needs {size} GB, and some room has to stay free.").format(
                size=f"{TOTAL_BYTES / 1e9:.1f}")
        with self.lock:
            if self.busy:
                return True, _("The download is under way.")
            self.busy, self.done, self.problem = True, 0, ""
            self.cancelled.clear()
        self.thread = threading.Thread(target=self._fetch, daemon=True)
        self.thread.start()
        return True, _("The download is under way.")

    def _fetch(self):
        problem = ""
        local.keep_awake(True)
        try:
            folder().mkdir(parents=True, exist_ok=True)
            before = 0
            for name, address, size, checksum in FILES:
                if not (folder() / name).is_file() and not self.cancelled.is_set():
                    self._get(name, address, checksum, before)
                before += size
                with self.lock:
                    self.done = before
        except SpeechError as error:
            problem = str(error)
        except (OSError, ValueError, http.client.HTTPException):
            problem = _("The download stopped. Check the internet connection and try again; it carries on where it was.")
        finally:
            local.keep_awake(False)
        if self.cancelled.is_set():
            problem = ""
            shutil.rmtree(folder(), ignore_errors=True)
        with self.lock:
            self.busy, self.problem = False, problem

    def _get(self, name, address, checksum, before):
        part = folder() / (name + ".part")
        have = part.stat().st_size if part.exists() else 0
        request = urllib.request.Request(address, headers={"User-Agent": "NozaOS", **({"Range": f"bytes={have}-"} if have else {})})
        try:
            response = urllib.request.urlopen(request, timeout=60)
        except urllib.error.HTTPError as error:
            if error.code != 416:
                raise
            response = None  # all of it is there already
        if response:
            with response, open(part, "ab" if response.status == 206 else "wb") as out:
                have = out.tell()
                while chunk := response.read(1 << 20):
                    if self.cancelled.is_set():
                        return
                    out.write(chunk)
                    have += len(chunk)
                    with self.lock:
                        self.done = before + have
        with open(part, "rb") as file:
            right = hashlib.file_digest(file, "sha256").hexdigest() == checksum
        if not right:
            part.unlink()
            raise SpeechError(_("The download was damaged on the way. Try again."))
        part.rename(folder() / name)

    def cancel(self):
        self.cancelled.set()
        if self.thread:
            self.thread.join(10)
        return True, _("The download was stopped.")

    def remove(self):
        with self.lock:
            if self.busy:
                return False, _("The download is under way.")
        stop()
        shutil.rmtree(folder(), ignore_errors=True)
        return True, _("It was removed from this PC.")


# -- all of it together ------------------------------------------------------------------

class Speech:
    def __init__(self):
        self.store = Store()
        self.voice = Voice()
        self.lock = threading.Lock()
        self.recorder = None
        self.idle = None

    def state(self):
        return {**self.store.state(), "listening": self.recorder is not None}

    def busy(self):
        return self.store.busy or self.recorder is not None or bool(self.voice.programs)

    def step(self, step):
        steps = {"download": self.store.download, "cancel": self.store.cancel, "remove": self.store.remove}
        done, message = steps[step]() if step in steps else (False, _("That was not understood."))
        return {"ok": done, "message": message}

    def listen(self):
        """The button went down."""
        if not (offered() and installed()):
            return {"ok": False, "message": _("Talking to the assistant is not set up yet. Open Settings > AI.")}
        self.voice.stop()
        with self.lock:
            old, self.recorder = self.recorder, None
            try:
                if old:
                    old.finish()
                recorder = self.recorder = Recorder()
            except SpeechError as error:
                return {"ok": False, "message": str(error)}
        # Loaded while the person speaks, so that they do not wait for it.
        threading.Thread(target=self._warm, daemon=True).start()
        recorder.ready.wait(READY_SECONDS)
        return {"ok": True, "message": "", "ready": recorder.ready.is_set(), "microphone": microphone()}

    @staticmethod
    def _warm():
        try:
            ensure_running()
        except SpeechError:
            pass  # hear() says so

    def heard(self, preferred="en"):
        """The button was let go."""
        with self.lock:
            if not self.recorder:
                return {"ok": False, "text": "", "message": ""}
            time.sleep(TAIL_SECONDS)
            recorder, self.recorder = self.recorder, None
        try:
            samples = recorder.finish()
            text, language, sure = hear(samples, preferred)
        except SpeechError as error:
            return {"ok": False, "text": "", "message": str(error)}
        finally:
            self._later_stop()
        return {"ok": True, "text": text, "language": language, "sure": sure, "message": ""}

    def drop(self):
        """Never mind: what was recorded is thrown away."""
        with self.lock:
            recorder, self.recorder = self.recorder, None
        if recorder:
            try:
                recorder.finish()
            except SpeechError:
                pass  # there was nothing to throw away
        self.voice.stop()
        return {"ok": True, "message": ""}

    def _later_stop(self):
        """The card's memory is given back after ten quiet minutes, or at
        once on a card that cannot hold both models."""
        if _card() < CARD_MB_BOTH:
            stop()
            return
        if self.idle:
            self.idle.cancel()
        self.idle = threading.Timer(IDLE_SECONDS, stop)
        self.idle.daemon = True
        self.idle.start()

    def close(self):
        self.drop()
        if self.idle:
            self.idle.cancel()
            stop()
