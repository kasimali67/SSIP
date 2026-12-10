"""POST /api/rag/query - multilingual answers from the official rules (RAG)."""
from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import CurrentUser, get_current_user
from app.db import get_session
from app.models.audit_log import AuditLog
from app.schemas.rag import RagQueryRequest, RagQueryResponse, SourceRef
from app.services import demo_cache
from app.services.embeddings import EmbeddingsUnavailable
from app.services.i18n import LocalizedAnswer, answer_in_language, get_translator
from app.services.llm_client import LLMUnavailable
from app.services.profiles import ensure_profile
from app.services.rag_engine import answer_question
from app.services.retrieval import RetrievalUnavailable

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.post("/query", response_model=RagQueryResponse)
async def query_rag(
    body: RagQueryRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RagQueryResponse:
    result: LocalizedAnswer
    try:
        result = await answer_in_language(
            body.question,
            body.language,
            translator=get_translator(settings),
            answer_fn=answer_question,
            strategy=settings.effective_rag_strategy,
        )
    except (LLMUnavailable, RetrievalUnavailable, EmbeddingsUnavailable) as exc:
        logger.warning("rag_live_failed", extra={"reason": type(exc).__name__})
        cached = demo_cache.lookup(settings, body.question, body.language)
        if cached is None:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "The answer service is not reachable right now. Please try again in a minute.",
            ) from exc
        result = cached
    else:
        if settings.demo_cache_record:
            demo_cache.store(settings, body.question, result)

    await ensure_profile(session, user)
    session.add(
        AuditLog(
            profile_id=None if user.is_mock else uuid.UUID(user.id),
            action="rag_query",
            metadata_={
                "chunks_used": len(result.sources),
                "language": result.language.value,
                "translation_status": result.translation_status,
            },
        )
    )
    await session.commit()
    return RagQueryResponse(
        answer=result.answer,
        sources=result.sources,
        language=result.language,
        translation_status=result.translation_status,
        provider=result.provider,
        fallback_used=result.fallback_used,
        found=result.found,
        source_details=[SourceRef(**detail) for detail in result.source_details],
    )
