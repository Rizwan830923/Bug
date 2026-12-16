"""Shared application and AI workflow for BUG HUNTER."""

from pathlib import Path

import ai
import db

MAX_CODE_LENGTH = 10_000


def review_submission(
    code: str, error_message: str = ""
) -> dict[str, bool | str]:
    """Validate a Python submission and return its AI review."""
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Python code is required.")
    if len(code) > MAX_CODE_LENGTH:
        raise ValueError(
            f"Python code must not exceed {MAX_CODE_LENGTH} characters."
        )
    if not isinstance(error_message, str):
        raise ValueError("Error message must be text.")

    review = ai.review_code(code, error_message)
    if not isinstance(review, str) or not review.strip():
        raise RuntimeError("AI returned an empty review.")

    return {"success": True, "review": review}


def save_conversation_exchange(
    user_message: str,
    assistant_message: str,
    conversation_id: str | None = None,
    db_path: str | Path = db.DEFAULT_DB_PATH,
) -> dict[str, str | list[dict[str, int | str]]]:
    """Save a chat exchange and return the conversation's message history."""
    if not isinstance(user_message, str) or not user_message.strip():
        raise ValueError("User message is required.")
    if not isinstance(assistant_message, str) or not assistant_message.strip():
        raise ValueError("Assistant message is required.")

    db.initialize_database(db_path)
    if conversation_id is None:
        conversation_id = db.create_conversation(db_path)

    db.save_message(conversation_id, "user", user_message, db_path)
    db.save_message(conversation_id, "assistant", assistant_message, db_path)
    return {
        "conversation_id": conversation_id,
        "messages": db.load_messages(conversation_id, db_path),
    }
