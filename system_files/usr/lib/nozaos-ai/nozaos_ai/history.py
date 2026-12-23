"""Conversations and the activity log, in one SQLite file per user."""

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
"""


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

    def clear(self):
        with self.lock:
            self.db.execute("DELETE FROM messages")
            self.db.commit()

    # -- activity log -----------------------------------------------------
    def log(self, action, arguments, kind, decision, result, undo=None):
        with self.lock:
            cursor = self.db.execute(
                "INSERT INTO activity (created, action, arguments, kind, decision, result, undo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (time.time(), action, json.dumps(arguments, sort_keys=True), kind, decision, result[:500],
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
