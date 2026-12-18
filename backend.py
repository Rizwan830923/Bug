"""Shared application and AI workflow for BUG HUNTER."""

import json
import re
from pathlib import Path
from typing import TypedDict
from uuid import UUID

import ai
import db

MAX_CODE_LENGTH = 10_000
MAX_ERROR_MESSAGE_LENGTH = 10_000
MAX_TOOL_ARGUMENT_LENGTH = 65_536
KNOWLEDGE_DIR = Path(__file__).resolve().parent / "docs" / "knowledge"
KNOWLEDGE_FILES = ("python_errors.md", "debugging_checklist.md")
CHUNK_SIZE = 500
CHUNK_OVERLAP = 75
MAX_PASSAGES = 3
STOP_WORDS = {
    "a", "about", "after", "again", "all", "also", "am", "an", "and", "any",
    "are", "as", "at", "be", "because", "before", "being", "but", "by", "can",
    "could", "do", "does", "for", "from", "had", "has", "have", "how", "i",
    "if", "in", "into", "is", "it", "its", "may", "might", "more", "most",
    "no", "not", "of", "on", "or", "our", "should", "so", "some", "such",
    "than", "that", "the", "their", "then", "there", "these", "they", "this",
    "those", "through", "to", "under", "up", "was", "we", "were", "what",
    "when", "where", "which", "while", "who", "why", "will", "with", "would",
    "you", "your",
}


class ConversationExchange(TypedDict):
    conversation_id: str
    messages: list[dict[str, int | str]]


def chunk_text(
    text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Split text into deterministic character chunks with overlap."""
    if not isinstance(text, str):
        raise ValueError("Document text must be a string.")
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Chunk size must be positive and overlap smaller than it.")
    if not text:
        return []

    step = chunk_size - overlap
    return [
        text[start : start + chunk_size]
        for start in range(0, len(text), step)
        if text[start : start + chunk_size].strip()
    ]


def _keywords(text: str) -> set[str]:
    """Return meaningful lowercase words from text."""
    return {
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if len(word) > 1 and word not in STOP_WORDS
    }


def retrieve_relevant_passages(query: str) -> list[dict[str, str | int]]:
    """Return up to three locally sourced passages matching query keywords."""
    if not isinstance(query, str):
        raise ValueError("Search query must be text.")

    query_words = _keywords(query)
    if not query_words:
        return []

    matches = []
    for source in KNOWLEDGE_FILES:
        document = (KNOWLEDGE_DIR / source).read_text(encoding="utf-8")
        for chunk_index, excerpt in enumerate(chunk_text(document)):
            score = len(query_words & _keywords(excerpt))
            if score:
                matches.append((score, source, chunk_index, excerpt))

    matches.sort(key=lambda item: (-item[0], item[1], item[2]))
    return [
        {"source": source, "excerpt": excerpt, "score": score}
        for score, source, _, excerpt in matches[:MAX_PASSAGES]
    ]


def handle_ai_tool_call(name: str, arguments_json: str) -> dict[str, object]:
    """Validate and execute the single allow-listed text-only AI tool."""
    if name != "locate_error_line":
        return {"success": False, "error": "Unsupported tool."}
    if not isinstance(arguments_json, str):
        return {"success": False, "error": "Tool arguments must be JSON text."}
    if len(arguments_json) > MAX_TOOL_ARGUMENT_LENGTH:
        return {"success": False, "error": "Tool arguments exceed the size limit."}

    try:
        arguments = json.loads(arguments_json)
    except (json.JSONDecodeError, RecursionError):
        return {"success": False, "error": "Tool arguments must be valid JSON."}

    if not isinstance(arguments, dict) or set(arguments) != {
        "code",
        "error_message",
    }:
        return {"success": False, "error": "Tool arguments are invalid."}

    code = arguments["code"]
    error_message = arguments["error_message"]
    if not isinstance(code, str) or not code.strip():
        return {"success": False, "error": "Python code is required."}
    if len(code) > MAX_CODE_LENGTH:
        return {"success": False, "error": "Python code exceeds the size limit."}
    if not isinstance(error_message, str):
        return {"success": False, "error": "Error message must be text."}
    if len(error_message) > MAX_ERROR_MESSAGE_LENGTH:
        return {"success": False, "error": "Error message exceeds the size limit."}

    return ai.locate_error_line(code, error_message)


def review_submission(
    code: str, error_message: str = "", question: str = ""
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
    if not isinstance(question, str):
        raise ValueError("Question must be text.")
    if len(question) > MAX_ERROR_MESSAGE_LENGTH:
        raise ValueError(
            f"Question must not exceed {MAX_ERROR_MESSAGE_LENGTH} characters."
        )

    if question:
        review = ai.review_code(
            code,
            error_message,
            tool_handler=handle_ai_tool_call,
            question=question,
        )
    else:
        review = ai.review_code(
            code,
            error_message,
            tool_handler=handle_ai_tool_call,
        )
    if not isinstance(review, str) or not review.strip():
        raise ai.AIMalformedResponseError(
            "The AI provider returned an unusable response."
        )

    return {"success": True, "review": review}


def save_conversation_exchange(
    user_message: str,
    assistant_message: str,
    conversation_id: str | None = None,
    db_path: str | Path = db.DEFAULT_DB_PATH,
) -> ConversationExchange:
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


def load_conversation_history(
    conversation_id: str,
) -> dict[str, bool | list[dict[str, int | str]]]:
    """Validate a conversation ID and load its messages chronologically."""
    if not isinstance(conversation_id, str):
        raise ValueError("Invalid conversation ID.")

    try:
        normalized_id = str(UUID(conversation_id))
    except ValueError as error:
        raise ValueError("Invalid conversation ID.") from error

    db.initialize_database()
    return {
        "success": True,
        "messages": db.load_messages(normalized_id),
    }
