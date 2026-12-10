"""Multilingual answers from the official rules (RAG).

POST /api/rag/query   one JSON answer.
POST /api/rag/stream  the same answer as Server-Sent Events (feature `streaming`):
    event: delta  data: {"text": "..."}        pieces of the answer, in order
    event: done   data: <RagQueryResponse>     the final answer (authoritative text, sources)
    event: error  data: {code, message, details}
  When no provider can answer before any text was sent, the saved demo answer is sent as one
  delta + done (provider "saved_demo"), exactly like /query. The frontend falls back to
  /query whenever the stream cannot be opened.
"""
from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_current_user
from app.core.request_context import current_request_id
from app.db import get_session, get_sessionmaker
from app.models.audit_log import AuditLog
from app.schemas.rag import RagQueryRequest, RagQueryResponse, SourceRef
from app.services import demo_cache
from app.services.answer_cache import get_answer_cache
from app.services.embeddings import EmbeddingsUnavailable
from app.services.i18n import Language, LocalizedAnswer, _localized, answer_in_language, get_translator, rag_system_prompt
from app.services.llm_client import LLMUnavailable
from app.services.profiles import ensure_profile
from app.services.rag_engine import answer_question, stream_answer
from app.services.retrieval import RetrievalUnavailable

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.post("/query", response_model=RagQueryResponse, dependencies=[Depends(rate_limit("rag", "rate_limit_rag_per_minute"))])
async def query_rag(
    body: RagQueryRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RagQueryResponse:
    answers = get_answer_cache()
    recent = answers.get(settings, body.question, body.language, body.service_id)
    if recent is not None:
        await _audit(session, user, recent)
        return _response(recent, cached=True)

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
        answers.put(settings, body.question, body.service_id, result)
        if settings.demo_cache_record:
            demo_cache.store(settings, body.question, result)

    await _audit(session, user, result)
    return _response(result)


async def _audit(session: AsyncSession, user: CurrentUser, result: LocalizedAnswer) -> None:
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


def _response(result: LocalizedAnswer, *, cached: bool = False) -> RagQueryResponse:
    return RagQueryResponse(
        cached=cached,
        answer=result.answer,
        sources=result.sources,
        language=result.language,
        translation_status=result.translation_status,
        provider=result.provider,
        fallback_used=result.fallback_used,
        found=result.found,
        source_details=[SourceRef(**detail) for detail in result.source_details],
    )


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _stream_events(body: RagQueryRequest, user: CurrentUser, settings: Settings) -> AsyncIterator[str]:
    language: Language = body.language
    answers = get_answer_cache()
    recent = answers.get(settings, body.question, language, body.service_id)
    if recent is not None:
        yield _sse("delta", {"text": recent.answer})
        async with get_sessionmaker()() as session:
            await _audit(session, user, recent)
        yield _sse("done", _response(recent, cached=True).model_dump(mode="json"))
        return

    sent_text = False
    result: LocalizedAnswer | None = None
    try:
        if language is not Language.EN and settings.effective_rag_strategy != "native":
            # Answer-then-translate cannot be streamed: send the finished answer as one piece.
            result = await answer_in_language(
                body.question, language, translator=get_translator(settings),
                answer_fn=answer_question, strategy=settings.effective_rag_strategy,
            )
            yield _sse("delta", {"text": result.answer})
        else:
            status_value = "skipped" if language is Language.EN else "success"
            async for event in stream_answer(body.question, rag_system_prompt(language, "native")):
                if event["type"] == "delta":
                    sent_text = True
                    yield _sse("delta", {"text": event["text"]})
                else:
                    final = event["result"]
                    result = _localized(final, language, str(final["answer"]), status_value)
    except (LLMUnavailable, RetrievalUnavailable, EmbeddingsUnavailable) as exc:
        logger.warning("rag_stream_live_failed", extra={"reason": type(exc).__name__, "after_text": sent_text})
        cached = None if sent_text else demo_cache.lookup(settings, body.question, body.language)
        if cached is None:
            message = (
                "The answer stopped part way. Please ask again."
                if sent_text
                else "The answer service is not reachable right now. Please try again in a minute."
            )
            yield _sse("error", {"code": 503, "message": message, "details": {"request_id": current_request_id()}})
            return
        result = cached
        yield _sse("delta", {"text": result.answer})
    else:
        if result is not None:
            answers.put(settings, body.question, body.service_id, result)
            if settings.demo_cache_record:
                demo_cache.store(settings, body.question, result)

    if result is None:  # pragma: no cover - stream_answer always ends with "done"
        return
    async with get_sessionmaker()() as session:
        await _audit(session, user, result)
    yield _sse("done", _response(result).model_dump(mode="json"))


@router.post("/stream", dependencies=[Depends(rate_limit("rag", "rate_limit_rag_per_minute"))])
async def stream_rag(
    body: RagQueryRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StreamingResponse:
    if not settings.feature_enabled("streaming"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Streaming answers are not switched on.")
    return StreamingResponse(
        _stream_events(body, user, settings),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
