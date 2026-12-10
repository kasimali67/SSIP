"""POST /api/feedback (thumbs up/down on an answer) and GET /api/feedback/summary (counts)."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db import get_session
from app.schemas.feedback import FeedbackRequest, FeedbackResponse, FeedbackSummary
from app.services.feedback import record_feedback, summarize_feedback

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


def _require_feedback(settings: Settings) -> None:
    if not settings.feature_enabled("feedback"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Answer feedback is not switched on.")


@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def post_feedback(
    body: FeedbackRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FeedbackResponse:
    _require_feedback(settings)
    await record_feedback(session, body)
    return FeedbackResponse()


@router.get("/summary", response_model=FeedbackSummary)
async def feedback_summary(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FeedbackSummary:
    _require_feedback(settings)
    return await summarize_feedback(session)
