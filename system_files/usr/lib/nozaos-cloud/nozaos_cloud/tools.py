"""Running the programs this one leans on: rclone, systemctl, journalctl,
fusermount3. All of them are found on PATH, which is how the tests put
stand-ins in their place.

With dry_run, a command that would change something is printed instead of
run, one per line, the way a shell takes it. Commands that only ask
(which drives rclone knows, whether a unit runs) are still run.

What rclone prints is handed back to the caller and goes nowhere else: it
is not logged and not printed. While signing in rclone writes a one-time
web address on its error stream, and rclone's settings hold the tokens.
"""

import shlex
import subprocess
import sys
import threading
import time

MISSING = 127  # the exit code for a program that is not installed
TOO_LONG = 124


class Stopped(Exception):
    """The person chose to stop waiting."""


class Tools:
    def __init__(self, dry_run=False, out=None):
        self.dry_run = dry_run
        self.out = out  # where --dry-run prints; sys.stdout when None

    def say(self, line):
        print(line, file=self.out or sys.stdout)

    def note(self, text):
        """A change that is not a command, said in a --dry-run."""
        if self.dry_run:
            self.say(f"# {text}")

    def run(self, command, changes=True, stop=None, limit=120):
        """Runs a command to its end. Returns (exit code, what it printed,
        what it printed as errors).

        stop, when given, is asked a few times a second; once it says True
        the command is ended and Stopped is raised. A command that runs
        longer than `limit` seconds is ended too and comes back with exit
        code TOO_LONG.
        """
        if self.dry_run and changes:
            self.say(shlex.join(command))
            return 0, "", ""
        try:
            started = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True, errors="replace")
        except OSError as error:
            return MISSING, "", str(error)
        deadline = time.monotonic() + limit
        try:
            while True:
                try:
                    out, err = started.communicate(timeout=0.2)
                    return started.returncode, out, err
                except subprocess.TimeoutExpired:
                    pass
                if stop is not None and stop():
                    self.end(started)
                    raise Stopped()
                if time.monotonic() > deadline:
                    self.end(started)
                    return TOO_LONG, "", "timed out"
        except BaseException:
            # Ctrl+C, or anything else: the command does not outlive us.
            self.end(started)
            raise

    @staticmethod
    def end(started):
        if started.poll() is not None:
            return
        started.terminate()
        try:
            started.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            started.kill()
            started.communicate()

    def start(self, command):
        """Starts a program and does not wait for it: a settings page, a
        window of Files. Returns whether it started."""
        if self.dry_run:
            self.say(shlex.join(command))
            return True
        try:
            started = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return False
        # Nobody waits for the window, but its end has to be taken note of.
        threading.Thread(target=started.wait, daemon=True).start()
        return True
