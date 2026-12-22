"""Private, local-only conversation memory for JARVIS.

Set JARVIS_MEMORY=off to disable persistence. Data stays in jarvis_memory.sqlite3
beside this file and is never sent to a remote service by this module.
"""
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "jarvis_memory.sqlite3"
ENABLED = os.getenv("JARVIS_MEMORY", "on").strip().lower() not in {"0", "off", "false", "no"}


def _connect():
    connection = sqlite3.connect(DB_PATH, timeout=5)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    return connection


def save_turn(user_text, assistant_text):
    if not ENABLED:
        return
    try:
        with _connect() as connection:
            connection.executemany(
                "INSERT INTO messages(role, content) VALUES (?, ?)",
                [("user", str(user_text)), ("assistant", str(assistant_text))]
            )
            # Keep the database compact and context focused.
            connection.execute(
                "DELETE FROM messages WHERE id NOT IN "
                "(SELECT id FROM messages ORDER BY id DESC LIMIT 80)"
            )
    except (OSError, sqlite3.Error):
        # Memory is an enhancement, never a reason to stop the assistant.
        pass


def load_recent_turns(limit=12):
    if not ENABLED or not DB_PATH.exists():
        return []
    try:
        with _connect() as connection:
            rows = connection.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (max(1, int(limit) * 2),)
            ).fetchall()
        return [{"role": role, "content": content} for role, content in reversed(rows)]
    except (OSError, sqlite3.Error):
        return []


def clear_memory():
    """Delete all locally stored conversation history."""
    if not DB_PATH.exists():
        return True
    try:
        with _connect() as connection:
            connection.execute("DELETE FROM messages")
        return True
    except (OSError, sqlite3.Error):
        return False
