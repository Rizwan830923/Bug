"""SQLite connection and conversation schema for BUG HUNTER."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "bug_hunter.sqlite3"


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a database connection with foreign-key enforcement enabled."""
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the conversation and message tables and their index if needed."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = get_connection(path)
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conversation_created_at
                ON messages (conversation_id, created_at);
            """
        )
    finally:
        connection.close()


def create_conversation(db_path: str | Path = DEFAULT_DB_PATH) -> str:
    """Create a conversation and return its unique ID."""
    conversation_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    connection = get_connection(db_path)
    try:
        with connection:
            connection.execute(
                "INSERT INTO conversations (id, created_at) VALUES (?, ?)",
                (conversation_id, created_at),
            )
    finally:
        connection.close()
    return conversation_id


def save_message(
    conversation_id: str,
    role: str,
    content: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Save a user or assistant message and return its row ID."""
    if not isinstance(content, str):
        raise ValueError("Message content must be text.")

    created_at = datetime.now(timezone.utc).isoformat()
    connection = get_connection(db_path)
    try:
        with connection:
            cursor = connection.execute(
                "INSERT INTO messages "
                "(conversation_id, role, content, created_at) "
                "VALUES (?, ?, ?, ?)",
                (conversation_id, role, content, created_at),
            )
            message_id = cursor.lastrowid
    finally:
        connection.close()
    return message_id


def load_messages(
    conversation_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, int | str]]:
    """Load a conversation's messages in chronological order."""
    connection = get_connection(db_path)
    try:
        rows = connection.execute(
            "SELECT id, conversation_id, role, content, created_at "
            "FROM messages WHERE conversation_id = ? "
            "ORDER BY created_at, id",
            (conversation_id,),
        ).fetchall()
    finally:
        connection.close()

    return [
        {
            "id": row[0],
            "conversation_id": row[1],
            "role": row[2],
            "content": row[3],
            "created_at": row[4],
        }
        for row in rows
    ]
