import sqlite3
import tempfile
import unittest
from pathlib import Path

import db


class ConversationDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "test.sqlite3"

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_initialization_is_repeatable_and_creates_only_two_tables(self):
        db.initialize_database(self.db_path)
        db.initialize_database(self.db_path)

        connection = db.get_connection(self.db_path)
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table' AND name NOT GLOB 'sqlite_*'"
                )
            }
            indexes = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'index' AND tbl_name = 'messages'"
                )
            }
        finally:
            connection.close()

        self.assertEqual(tables, {"conversations", "messages"})
        self.assertEqual(indexes, {"idx_messages_conversation_created_at"})

    def test_only_user_and_assistant_roles_are_accepted(self):
        db.initialize_database(self.db_path)
        connection = db.get_connection(self.db_path)
        try:
            connection.execute(
                "INSERT INTO conversations (id, created_at) VALUES (?, ?)",
                ("conversation-1", "2026-12-16T12:00:00"),
            )
            for role in ("user", "assistant"):
                connection.execute(
                    "INSERT INTO messages "
                    "(conversation_id, role, content, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    ("conversation-1", role, "Message", "2026-12-16T12:00:01"),
                )

            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO messages "
                    "(conversation_id, role, content, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (
                        "conversation-1",
                        "system",
                        "Not an allowed role",
                        "2026-12-16T12:00:02",
                    ),
                )
        finally:
            connection.close()

    def test_foreign_keys_are_enabled_and_delete_cascades(self):
        db.initialize_database(self.db_path)
        connection = db.get_connection(self.db_path)
        try:
            self.assertEqual(
                connection.execute("PRAGMA foreign_keys").fetchone()[0],
                1,
            )
            connection.execute(
                "INSERT INTO conversations (id, created_at) VALUES (?, ?)",
                ("conversation-1", "2026-12-16T12:00:00"),
            )
            connection.execute(
                "INSERT INTO messages "
                "(conversation_id, role, content, created_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    "conversation-1",
                    "user",
                    "A message",
                    "2026-12-16T12:00:01",
                ),
            )
            connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                ("conversation-1",),
            )

            remaining_messages = connection.execute(
                "SELECT COUNT(*) FROM messages"
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(remaining_messages, 0)

    def test_messages_are_loaded_chronologically_for_their_conversation(self):
        db.initialize_database(self.db_path)
        conversation_id = db.create_conversation(self.db_path)
        other_conversation_id = db.create_conversation(self.db_path)

        db.save_message(conversation_id, "user", "Question", self.db_path)
        db.save_message(conversation_id, "assistant", "Answer", self.db_path)
        db.save_message(
            other_conversation_id, "user", "Another conversation", self.db_path
        )

        messages = db.load_messages(conversation_id, self.db_path)

        self.assertEqual(
            [(message["role"], message["content"]) for message in messages],
            [("user", "Question"), ("assistant", "Answer")],
        )

    def test_sql_looking_content_is_stored_as_data(self):
        db.initialize_database(self.db_path)
        conversation_id = db.create_conversation(self.db_path)
        sql_looking_text = "'; DROP TABLE messages; --"

        db.save_message(
            conversation_id,
            "user",
            sql_looking_text,
            self.db_path,
        )
        messages = db.load_messages(conversation_id, self.db_path)
        connection = db.get_connection(self.db_path)
        try:
            table_exists = connection.execute(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name = ?",
                ("messages",),
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(messages[0]["content"], sql_looking_text)
        self.assertEqual(table_exists, 1)
