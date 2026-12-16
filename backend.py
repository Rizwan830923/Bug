"""Shared application and AI workflow for BUG HUNTER."""

import ai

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
