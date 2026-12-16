"""Gemini client, prompts, and AI calls for BUG HUNTER."""

import os

from dotenv import load_dotenv
from openai import AuthenticationError, OpenAI

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-2.5-flash"


def check_gemini_connection() -> str:
    """Send a minimal request to Gemini and return its text response."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Set it in .env or the environment."
        )

    client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with: OK"}],
            max_tokens=5,
        )
    except AuthenticationError:
        raise RuntimeError(
            "Gemini authentication failed. Check GEMINI_API_KEY."
        ) from None

    return response.choices[0].message.content or ""
