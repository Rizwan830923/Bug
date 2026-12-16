"""FastAPI routes for BUG HUNTER."""

import sqlite3

from fastapi import FastAPI, HTTPException, Response
from openai import OpenAIError
from pydantic import BaseModel, ConfigDict

import ai
import backend


class ReviewRequest(BaseModel):
    """Request body for a static code review."""

    model_config = ConfigDict(extra="forbid")

    code: str
    error_message: str = ""
    question: str = ""


class ReviewResponse(BaseModel):
    """Successful static code review response."""

    success: bool
    review: str


class HealthResponse(BaseModel):
    """Public API health status."""

    status: str
    service: str


class HistoryMessage(BaseModel):
    """A stored message in a conversation."""

    id: int
    conversation_id: str
    role: str
    content: str
    created_at: str


class HistoryResponse(BaseModel):
    """Conversation history response."""

    success: bool
    messages: list[HistoryMessage]


app = FastAPI(title="BUG HUNTER API")


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return the public API health status without configuration details."""
    return HealthResponse(status="ok", service="bug-hunter-api")


@app.post("/api/review", response_model=ReviewResponse)
def review_submission(
    request: ReviewRequest, response: Response
) -> ReviewResponse:
    """Review submitted code without executing it."""
    try:
        if request.question.strip():
            result = backend.review_submission(
                request.code,
                request.error_message,
                question=request.question,
            )
        else:
            result = backend.review_submission(request.code, request.error_message)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ai.AIRateLimitError:
        raise HTTPException(
            status_code=429,
            detail="The AI provider is rate limiting requests. Try again shortly.",
        ) from None
    except ai.AIConfigurationError:
        raise HTTPException(
            status_code=503,
            detail="AI credentials are missing or invalid.",
        ) from None
    except ai.AITimeoutError:
        raise HTTPException(
            status_code=503,
            detail="The AI provider timed out. Try again.",
        ) from None
    except ai.AIMalformedResponseError:
        raise HTTPException(
            status_code=503,
            detail="The AI provider returned an unusable response.",
        ) from None
    except (ai.AIServiceError, OpenAIError):
        raise HTTPException(
            status_code=503,
            detail="AI review is temporarily unavailable.",
        ) from None

    user_message = request.question.strip() or "Code review request"
    try:
        history = backend.save_conversation_exchange(
            user_message,
            result["review"],
        )
    except (OSError, sqlite3.Error):
        raise HTTPException(
            status_code=500,
            detail="Review completed, but conversation history could not be saved.",
        ) from None

    response.headers["X-Conversation-ID"] = history["conversation_id"]
    return ReviewResponse(**result)


@app.get("/api/history/{conversation_id}", response_model=HistoryResponse)
def conversation_history(conversation_id: str) -> HistoryResponse:
    """Load a conversation's messages in chronological order."""
    try:
        result = backend.load_conversation_history(conversation_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except (OSError, sqlite3.Error):
        raise HTTPException(
            status_code=500,
            detail="Conversation history is unavailable.",
        ) from None

    return HistoryResponse(**result)
