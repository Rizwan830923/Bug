"""FastAPI routes for BUG HUNTER."""

from fastapi import FastAPI, HTTPException
from openai import OpenAIError
from pydantic import BaseModel, ConfigDict

import backend


class ReviewRequest(BaseModel):
    """Request body for a static code review."""

    model_config = ConfigDict(extra="forbid")

    code: str
    error_message: str = ""


class ReviewResponse(BaseModel):
    """Successful static code review response."""

    success: bool
    review: str


app = FastAPI(title="BUG HUNTER API")


@app.post("/api/review", response_model=ReviewResponse)
def review_submission(request: ReviewRequest) -> ReviewResponse:
    """Review submitted code without executing it."""
    try:
        result = backend.review_submission(request.code, request.error_message)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (OpenAIError, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="AI review is temporarily unavailable.",
        ) from None

    return ReviewResponse(**result)
