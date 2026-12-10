"""Answer feedback stored in audit_log (action "answer_feedback").

Only what is needed to count usefulness per language and provider is stored. The row
never links to a person: profile_id stays NULL even for signed-in users.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.schemas.feedback import FeedbackRequest, FeedbackSummary

FEEDBACK_ACTION = "answer_feedback"


def feedback_metadata(body: FeedbackRequest) -> dict[str, Any]:
    return {
        "helpful": body.helpful,
        "language": body.language.value,
        "provider": body.provider,
        "found": body.found,
        "source_ids": list(body.source_ids),
    }


async def record_feedback(session: AsyncSession, body: FeedbackRequest) -> None:
    session.add(AuditLog(profile_id=None, action=FEEDBACK_ACTION, metadata_=feedback_metadata(body)))
    await session.commit()


async def summarize_feedback(session: AsyncSession) -> FeedbackSummary:
    rows = (await session.execute(select(AuditLog.metadata_).where(AuditLog.action == FEEDBACK_ACTION))).scalars().all()
    by_language: dict[str, dict[str, int]] = defaultdict(lambda: {"helpful": 0, "not_helpful": 0})
    helpful = 0
    for metadata in rows:
        language = str(metadata.get("language", "unknown"))
        if metadata.get("helpful") is True:
            helpful += 1
            by_language[language]["helpful"] += 1
        else:
            by_language[language]["not_helpful"] += 1
    total = len(rows)
    return FeedbackSummary(total=total, helpful=helpful, not_helpful=total - helpful, by_language=dict(by_language))
