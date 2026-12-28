"""Conversations, the activity log and what the person said about the
answers, in one SQLite file per user. Nothing in it leaves the PC by itself."""

import json
import sqlite3
import threading
import time

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    conversation TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,   -- what the person sees
    sent TEXT,               -- what the model gets, when that differs
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_by_conversation ON messages (conversation, id);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY,
    created REAL NOT NULL,
    action TEXT NOT NULL,
    arguments TEXT NOT NULL,
    kind TEXT NOT NULL,      -- read, change or admin
    decision TEXT NOT NULL,  -- allowed, yes, no, refused, timeout
    result TEXT NOT NULL,
    undo TEXT                -- how to put it back, when that is possible
);
-- What was carried out while a conversation was answered: the check-ups
-- that ran and the actions that went through. A note about what worked
-- (notes.py) is written from these.
CREATE TABLE IF NOT EXISTS steps (
    id INTEGER PRIMARY KEY,
    conversation TEXT NOT NULL,
    created REAL NOT NULL,
    action TEXT NOT NULL,
    arguments TEXT NOT NULL,
    kind TEXT NOT NULL,      -- read, change or admin
    result TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS steps_by_conversation ON steps (conversation, id);
-- "Helped" and "Did not help". No text of the conversation is kept here.
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY,
    created REAL NOT NULL,
    conversation TEXT NOT NULL,  -- empty when it is about a check-up's own result
    answer TEXT NOT NULL,        -- the id the answer had while it arrived; may be empty
    checkup TEXT NOT NULL,       -- the check-up's name, when it is about one
    helped INTEGER NOT NULL,     -- 1 or 0
    note TEXT NOT NULL,          -- the note written because of it, if any
    used TEXT NOT NULL           -- the notes the answer was given: a JSON list of ids
);
"""


# Characters of a result the activity log keeps: enough for the start of
# what a command printed.
LOGGED = 2000

class History:
    def __init__(self, path=None):
        if path is None:
            config.data_dir().mkdir(parents=True, exist_ok=True)
            path = config.data_dir() / "history.db"
        self.lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self):
        with self.lock:
            self.db.close()

    def add(self, conversation, role, content, sent=None):
        with self.lock:
            self.db.execute(
                "INSERT INTO messages (conversation, role, content, sent, created) VALUES (?, ?, ?, ?, ?)",
                (conversation, role, content, sent, time.time()),
            )
            self.db.commit()

    def messages(self, conversation, limit=200):
        with self.lock:
            rows = self.db.execute(
                "SELECT role, content, sent FROM (SELECT * FROM messages WHERE conversation = ? ORDER BY id DESC LIMIT ?) ORDER BY id",
                (conversation, limit),
            ).fetchall()
        return [{"role": role, "content": content, "sent": sent} for role, content, sent in rows]

    def for_model(self, conversation, limit=24):
        return [
            {"role": entry["role"], "content": entry["sent"] or entry["content"]}
            for entry in self.messages(conversation, limit)
        ]

    def last_question(self, conversation):
        """When the newest question of a conversation was asked (seconds since
        1970), or None."""
        with self.lock:
            row = self.db.execute(
                "SELECT created FROM messages WHERE conversation = ? AND role = 'user' ORDER BY id DESC LIMIT 1", (conversation,)
            ).fetchone()
        return row[0] if row else None

    def forget_since(self, conversation, moment):
        """Takes out what was said and done in a conversation from a moment
        on. The activity log is another list and keeps everything."""
        with self.lock:
            for table in ("messages", "steps"):
                self.db.execute(f"DELETE FROM {table} WHERE conversation = ? AND created >= ?", (conversation, moment))
            self.db.commit()

    def latest_conversation(self):
        """The conversation that was added to last, or "" when there is none."""
        with self.lock:
            row = self.db.execute("SELECT conversation FROM messages ORDER BY id DESC LIMIT 1").fetchone()
        return row[0] if row else ""

    def clear(self):
        with self.lock:
            self.db.execute("DELETE FROM messages")
            self.db.execute("DELETE FROM steps")
            self.db.commit()

    # -- what was carried out in a conversation ---------------------------
    def add_step(self, conversation, action, arguments, kind, result):
        with self.lock:
            self.db.execute(
                "INSERT INTO steps (conversation, created, action, arguments, kind, result) VALUES (?, ?, ?, ?, ?, ?)",
                (conversation, time.time(), action, json.dumps(arguments, sort_keys=True), kind, str(result)[:500]),
            )
            self.db.commit()

    def steps(self, conversation, limit=50):
        """Oldest first: {"action", "arguments", "kind", "result", "time"}."""
        with self.lock:
            rows = self.db.execute(
                "SELECT action, arguments, kind, result, created FROM (SELECT * FROM steps WHERE conversation = ? ORDER BY id DESC LIMIT ?) ORDER BY id",
                (conversation, limit),
            ).fetchall()
        return [{"action": row[0], "arguments": json.loads(row[1]), "kind": row[2], "result": row[3], "time": row[4]}
                for row in rows]

    def asked_before(self, conversation, moment):
        """What the person wrote last in a conversation up to a moment
        (seconds since 1970), or "" when they had written nothing yet."""
        with self.lock:
            row = self.db.execute(
                "SELECT content FROM messages WHERE conversation = ? AND role = 'user' AND created <= ? ORDER BY id DESC LIMIT 1",
                (conversation, moment),
            ).fetchone()
        return row[0] if row else ""

    # -- helped, or did not help --------------------------------------------
    def add_feedback(self, conversation, answer, checkup, helped, used=()):
        """Keeps one verdict and returns its id. A second verdict about the
        same answer takes the place of the first."""
        with self.lock:
            if conversation:
                self.db.execute("DELETE FROM feedback WHERE conversation = ? AND answer = ?", (conversation, answer))
            cursor = self.db.execute(
                "INSERT INTO feedback (created, conversation, answer, checkup, helped, note, used) VALUES (?, ?, ?, ?, ?, '', ?)",
                (time.time(), conversation, answer, checkup, 1 if helped else 0, json.dumps(list(used))),
            )
            self.db.commit()
            return cursor.lastrowid

    def verdict(self, conversation, answer):
        """What was said about an answer so far: True (helped), False, or
        None when nothing was."""
        with self.lock:
            row = self.db.execute(
                "SELECT helped FROM feedback WHERE conversation = ? AND answer = ? ORDER BY id DESC LIMIT 1",
                (conversation, answer),
            ).fetchone()
        return bool(row[0]) if row else None

    def set_feedback_note(self, entry_id, note):
        with self.lock:
            self.db.execute("UPDATE feedback SET note = ? WHERE id = ?", (note, entry_id))
            self.db.commit()

    def feedback(self, limit=50):
        with self.lock:
            rows = self.db.execute(
                "SELECT id, created, conversation, answer, checkup, helped, note, used FROM feedback ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"id": row[0], "time": row[1], "conversation": row[2], "answer": row[3], "checkup": row[4],
             "helped": bool(row[5]), "note": row[6], "used": json.loads(row[7])}
            for row in rows
        ]

    # -- activity log -----------------------------------------------------
    def log(self, action, arguments, kind, decision, result, undo=None):
        with self.lock:
            cursor = self.db.execute(
                "INSERT INTO activity (created, action, arguments, kind, decision, result, undo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (time.time(), action, json.dumps(arguments, sort_keys=True), kind, decision, result[:LOGGED],
                 json.dumps(undo) if undo else None),
            )
            self.db.commit()
            return cursor.lastrowid

    def activity(self, limit=50):
        with self.lock:
            rows = self.db.execute(
                "SELECT id, created, action, arguments, kind, decision, result, undo FROM activity ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"id": row[0], "time": row[1], "action": row[2], "arguments": json.loads(row[3]), "kind": row[4],
             "decision": row[5], "result": row[6], "can_undo": bool(row[7])}
            for row in rows
        ]

    def last_undo(self):
        with self.lock:
            row = self.db.execute(
                "SELECT id, action, undo FROM activity WHERE undo IS NOT NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        return {"id": row[0], "action": row[1], "undo": json.loads(row[2])}

    def clear_undo(self, entry_id):
        with self.lock:
            self.db.execute("UPDATE activity SET undo = NULL WHERE id = ?", (entry_id,))
            self.db.commit()
