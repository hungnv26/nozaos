#!/usr/bin/env python3
"""The receiver for reports from NozaOS PCs. NOT DEPLOYED: see README.md.

Plain Python, nothing to install. It listens on this machine only
(127.0.0.1) and expects a web server in front of it that does the https.

    POST /report    a problem report, as the person saw it: plain text
                    starting with "NozaOS problem report, format 1".
                    Kept as <folder>/reports/<reference>.txt; the answer
                    is {"id": "<reference>"}. The reference is random.
    POST /health    a health note of four lines. Adds one to a counter in
                    <folder>/health.json and keeps nothing else.

What it keeps about who sent something: nothing. The sender's address is
used to slow down a flood, in memory, scrambled with a key that is made
when the program starts and never written anywhere; it is in no log line
and in no file. Reports older than the keeping time are deleted.

Settings, all from the environment:

    NOZAOS_RECEIVER_DIR       where things are kept     /var/lib/nozaos-reports
    NOZAOS_RECEIVER_PORT      port on 127.0.0.1         8377
    NOZAOS_RECEIVER_KEEP_DAYS days a report is kept     90
"""

import hashlib
import json
import os
import pathlib
import re
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPORT_MARKER = "NozaOS problem report, format 1"
HEALTH_MARKER = "NozaOS health note, format 1"
REPORT_LIMIT = 200_000  # bytes
HEALTH_LIMIT = 400
REPORTS_PER_HOUR = 5  # from one address
NOTES_PER_DAY = 10  # from one address
MOST_REPORTS_KEPT = 5000
MOST_COUNTERS = 1000
KEEP_DAYS = 90
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, no 1/I

VERSION = re.compile(r"[0-9A-Za-z][0-9A-Za-z .()+_-]{0,39}")
VARIANTS = ("standard", "nvidia")
OUTCOMES = ("updated", "went back")


def new_reference():
    """Eight random letters and digits, as "K7QF-2M9X". Made from nothing
    but chance: it says nothing about the report or who sent it."""
    letters = "".join(secrets.choice(ALPHABET) for _count in range(8))
    return letters[:4] + "-" + letters[4:]


def parse_health(text):
    """(version, variant, outcome) of a health note, or None when it is
    anything else. Only these three things are ever counted."""
    lines = text.strip().splitlines()
    if len(lines) != 4 or lines[0].strip() != HEALTH_MARKER:
        return None
    values = {}
    for line, name in zip(lines[1:], ("Version", "Variant", "Result")):
        label, colon, value = line.partition(":")
        if label.strip() != name or not colon:
            return None
        values[name] = value.strip()
    if not VERSION.fullmatch(values["Version"]):
        return None
    if values["Variant"] not in VARIANTS or values["Result"] not in OUTCOMES:
        return None
    return values["Version"], values["Variant"], values["Result"]


class Limiter:
    """Says no to an address that sends too much. Nothing is written down,
    and the addresses are kept scrambled, with a key that dies with the
    program."""

    def __init__(self, clock=time.monotonic):
        self._key = secrets.token_bytes(32)
        self._seen = {}
        self._lock = threading.Lock()
        self._clock = clock

    def allow(self, address, kind, most, seconds):
        who = hashlib.blake2b((kind + "|" + address).encode("utf-8", "replace"), key=self._key, digest_size=16).digest()
        now = self._clock()
        with self._lock:
            times = [moment for moment in self._seen.get(who, ()) if now - moment < seconds]
            allowed = len(times) < most
            if allowed:
                times.append(now)
            self._seen[who] = times
            if len(self._seen) > 50_000:  # forget everyone whose time is up
                self._seen = {key: kept for key, kept in self._seen.items() if kept and now - kept[-1] < 86_400}
            return allowed


class Store:
    """The folder where reports and counters are kept."""

    def __init__(self, folder, keep_days=KEEP_DAYS, clock=time.time):
        self.folder = pathlib.Path(folder)
        self.reports = self.folder / "reports"
        self.health = self.folder / "health.json"
        self.keep_days = keep_days
        self._clock = clock
        self._lock = threading.Lock()
        self._last_tidy = 0.0
        self.reports.mkdir(parents=True, exist_ok=True)
        os.chmod(self.reports, 0o700)

    def tidy(self, force=False):
        """Deletes reports older than the keeping time; at most hourly."""
        now = self._clock()
        if not force and now - self._last_tidy < 3600:
            return
        self._last_tidy = now
        for path in self.reports.glob("*.txt"):
            try:
                if now - path.stat().st_mtime > self.keep_days * 86_400:
                    path.unlink()
            except OSError:
                pass

    def add_report(self, body):
        """Keeps a report; returns its reference, or None when the folder
        is full."""
        with self._lock:
            self.tidy()
            if sum(1 for _path in self.reports.glob("*.txt")) >= MOST_REPORTS_KEPT:
                return None
            for _attempt in range(20):
                reference = new_reference()
                path = self.reports / f"{reference}.txt"
                try:
                    with open(path, "xb") as handle:  # never over another report
                        handle.write(body)
                except FileExistsError:
                    continue
                os.chmod(path, 0o600)
                return reference
        return None

    def count(self, version, variant, outcome):
        """Adds one to a counter. False when there are too many counters,
        which only a flood of made-up versions would cause."""
        with self._lock:
            try:
                counts = json.loads(self.health.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                counts = {}
            if not isinstance(counts, dict):
                counts = {}
            if version not in counts and len(counts) >= MOST_COUNTERS:
                return False
            by_outcome = counts.setdefault(version, {}).setdefault(variant, {})
            by_outcome[outcome] = int(by_outcome.get(outcome, 0)) + 1
            scratch = self.health.with_suffix(".new")
            scratch.write_text(json.dumps(counts, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            os.replace(scratch, self.health)
            return True


def make_handler(store, limiter):
    class Handler(BaseHTTPRequestHandler):
        server_version = "nozaos-report-receiver"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *arguments):
            """Nothing: the default line starts with the sender's address."""

        def note(self, status, size=0):
            # What the service's log holds: no address, nothing of the body.
            print(f"{self.command} {self.path.split('?')[0][:40]} {status} {size}", file=sys.stderr, flush=True)

        def answer(self, status, payload, size=0):
            body = (json.dumps(payload) + "\n").encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True
            self.note(status, size)

        def sender(self):
            """Who is sending, for the limiter only. The web server in
            front adds the real address as the last entry of
            X-Forwarded-For; whatever the sender wrote there comes before
            it and is ignored."""
            forwarded = self.headers.get("X-Forwarded-For", "")
            last = forwarded.split(",")[-1].strip()
            return last or self.client_address[0]

        def body(self, limit):
            """The request's body, or None after answering why not."""
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self.answer(411, {"error": "the length is missing"})
                return None
            if length <= 0:
                self.answer(400, {"error": "empty"})
                return None
            if length > limit:
                # Taken off the wire and thrown away, a megabyte at most, so
                # that the sender gets to hear the answer.
                left = min(length, 1_000_000)
                while left > 0:
                    chunk = self.rfile.read(min(left, 65_536))
                    if not chunk:
                        break
                    left -= len(chunk)
                self.answer(413, {"error": "too large"}, length)
                return None
            data = self.rfile.read(length)
            if len(data) != length:
                self.answer(400, {"error": "cut short"})
                return None
            return data

        def do_POST(self):
            self.connection.settimeout(20)
            path = self.path.split("?")[0].rstrip("/")
            if path == "/report":
                if not limiter.allow(self.sender(), "report", REPORTS_PER_HOUR, 3600):
                    return self.answer(429, {"error": "too many"})
                data = self.body(REPORT_LIMIT)
                if data is None:
                    return None
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    return self.answer(400, {"error": "not text"}, len(data))
                if text.split("\n", 1)[0].strip() != REPORT_MARKER or "\x00" in text:
                    return self.answer(400, {"error": "not a report"}, len(data))
                reference = store.add_report(data)
                if reference is None:
                    return self.answer(503, {"error": "full"}, len(data))
                return self.answer(201, {"id": reference}, len(data))
            if path == "/health":
                if not limiter.allow(self.sender(), "health", NOTES_PER_DAY, 86_400):
                    return self.answer(429, {"error": "too many"})
                data = self.body(HEALTH_LIMIT)
                if data is None:
                    return None
                parsed = parse_health(data.decode("utf-8", "replace"))
                if parsed is None:
                    return self.answer(400, {"error": "not a health note"}, len(data))
                if not store.count(*parsed):
                    return self.answer(503, {"error": "full"}, len(data))
                return self.answer(200, {"ok": True}, len(data))
            return self.answer(404, {"error": "no such place"})

        def do_GET(self):
            # Nothing can be read back: no list, no report, no counter.
            self.answer(404, {"error": "no such place"})

        do_HEAD = do_PUT = do_DELETE = do_GET

    return Handler


def make_server(folder, port=0, keep_days=KEEP_DAYS, host="127.0.0.1"):
    store = Store(folder, keep_days)
    store.tidy(force=True)
    server = ThreadingHTTPServer((host, port), make_handler(store, Limiter()))
    server.daemon_threads = True
    server.store = store
    return server


def main():
    folder = os.environ.get("NOZAOS_RECEIVER_DIR", "/var/lib/nozaos-reports")
    port = int(os.environ.get("NOZAOS_RECEIVER_PORT", "8377"))
    keep_days = int(os.environ.get("NOZAOS_RECEIVER_KEEP_DAYS", str(KEEP_DAYS)))
    server = make_server(folder, port, keep_days)
    print(f"listening on 127.0.0.1:{port}, keeping reports {keep_days} days in {folder}", file=sys.stderr, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
