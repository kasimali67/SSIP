"""Retrieval-augmented answers: multilingual embedding -> retriever -> LLM chain.

The question is embedded as asked (Gujarati, Hindi or English): the embedding model is
multilingual, so no translation is needed before retrieval. The retriever comes from the
profile factory (local numpy index in demo, pgvector in full). The LLM answers only from
the retrieved context; with no relevant chunk the LLM is not called at all.
"""
from __future__ import annotations

from typing import Any

from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.services.embeddings import get_embedding
from app.services.llm import LLMResult
from app.services.llm_client import chat_text_result
from app.services.retrieval import RetrievedChunk, get_retriever

DEFAULT_MATCH_COUNT = 5
NO_INFO_MESSAGE = (
    "No information is available in the indexed checklists to answer this question."
)
DEFAULT_SYSTEM_PROMPT = (
    "You answer questions using only the provided context about Indian government "
    "form applications. If the context does not contain the answer, state that the "
    "information is not available. Never invent details."
)


def max_cosine_distance() -> float:
    return get_settings().rag_max_distance


def select_relevant(matches: list[Any], max_distance: float, margin: float | None) -> list[Any]:
    """Chunks within the absolute cut-off, and (when margin is set) within `margin` of the
    best match, so a clearly better document is not padded with loosely related ones."""
    within = [match for match in matches if float(match[2]) <= max_distance]
    if not within or margin is None:
        return within
    best = min(float(match[2]) for match in within)
    return [match for match in within if float(match[2]) <= best + margin]


async def similarity_search(
    query_embedding: list[float],
    match_count: int = DEFAULT_MATCH_COUNT,
) -> list[RetrievedChunk]:
    return await get_retriever().search(query_embedding, match_count)


async def _call_llm(question: str, contexts: list[str], system_prompt: str) -> LLMResult:
    joined = "\n\n---\n\n".join(contexts)
    user = f"Context:\n{joined}\n\nQuestion: {question}"
    return await chat_text_result(system_prompt, user)


def _source_details(relevant: list[Any]) -> list[dict[str, str]]:
    details: list[dict[str, str]] = []
    seen: set[str] = set()
    for match in relevant:
        source = str(match[1])
        if source in seen:
            continue
        seen.add(source)
        title = match[3] if len(match) > 3 and match[3] else source
        url = match[4] if len(match) > 4 else ""
        details.append({"id": source, "title": str(title), "url": str(url)})
    return details


async def answer_question(
    question: str,
    system_prompt: str | None = None,
) -> dict[str, Any]:
    embedding = await run_in_threadpool(get_embedding, question)
    settings = get_settings()
    matches = await similarity_search(embedding, settings.rag_top_k)
    relevant = select_relevant(matches, max_cosine_distance(), settings.rag_relative_margin)

    if not relevant:
        return {
            "answer": NO_INFO_MESSAGE,
            "sources": [],
            "source_details": [],
            "chunks_used": 0,
            "found": False,
            "provider": "none",
            "fallback_used": False,
        }

    reply = await _call_llm(
        question,
        [match[0] for match in relevant],
        system_prompt or DEFAULT_SYSTEM_PROMPT,
    )
    result = reply if isinstance(reply, LLMResult) else LLMResult(text=str(reply), provider="unknown")

    details = _source_details(relevant)
    return {
        "answer": result.text,
        "sources": [detail["id"] for detail in details],
        "source_details": details,
        "chunks_used": len(relevant),
        "found": True,
        "provider": result.provider,
        "fallback_used": result.fallback_used,
    }
