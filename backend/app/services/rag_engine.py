"""Retrieval-augmented answers: multilingual embedding -> retriever -> LLM chain.

The question is embedded as asked (Gujarati, Hindi or English): the embedding model is
multilingual, so no translation is needed before retrieval. The retriever comes from the
profile factory (local numpy index in demo, pgvector in full). The LLM answers only from
the retrieved context; with no relevant chunk the LLM is not called at all.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.services.embeddings import get_embedding
from app.services.llm import LLMResult, build_llm_chain
from app.services.llm_client import chat_text_result
from app.services.retrieval import RetrievedChunk, get_retriever
from app.services.retrieval.blend import CANDIDATE_POOL, blend

DEFAULT_MATCH_COUNT = 5
NO_INFO_MESSAGE = (
    "No information is available in the indexed official pages to answer this question."
)
# The model replies with exactly this marker when the context does not answer the question;
# the answer is then reported as not found (the UI shows its "could not find" card).
NOT_FOUND_MARKER = "NOT_FOUND"
DEFAULT_SYSTEM_PROMPT = (
    "You answer questions using only the provided context about Indian government "
    "form applications. Never invent details. If the context does not contain the "
    f"answer, reply with exactly {NOT_FOUND_MARKER} and nothing else."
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


def with_same_source_context(matches: list[Any], relevant: list[Any]) -> list[Any]:
    """The relevant chunks, then the other retrieved chunks of the same documents.

    Citations still come from `relevant` only; the extra chunks give the model the rest of
    a short document (e.g. the sentence with the processing time) that the margin cut off.
    """
    sources = {str(match[1]) for match in relevant}
    extra = [match for match in matches if str(match[1]) in sources and match not in relevant]
    return list(relevant) + extra


def is_not_found_reply(text: str) -> bool:
    return text.strip().strip(".!*` ").upper() == NOT_FOUND_MARKER


async def similarity_search(
    query_embedding: list[float],
    match_count: int = DEFAULT_MATCH_COUNT,
) -> list[RetrievedChunk]:
    return await get_retriever().search(query_embedding, match_count)


async def _call_llm(question: str, contexts: list[str], system_prompt: str) -> LLMResult:
    return await chat_text_result(system_prompt, _user_prompt(question, contexts))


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


async def _retrieve(question: str) -> tuple[list[Any], list[Any]]:
    """Dense candidates, re-ranked with the service-name keyword signal (blend.py), then thresholds."""
    embedding = await run_in_threadpool(get_embedding, question)
    settings = get_settings()
    candidates = await similarity_search(embedding, max(settings.rag_top_k, CANDIDATE_POOL))
    matches = blend(question, candidates, settings.rag_top_k)
    return matches, select_relevant(matches, max_cosine_distance(), settings.rag_relative_margin)


def _no_match_result() -> dict[str, Any]:
    return {
        "answer": NO_INFO_MESSAGE,
        "sources": [],
        "source_details": [],
        "chunks_used": 0,
        "found": False,
        "provider": "none",
        "fallback_used": False,
    }


def _final_result(text: str, relevant: list[Any], provider: str, fallback_used: bool) -> dict[str, Any]:
    if is_not_found_reply(text):
        # The model read the official text and found no answer: nothing to cite.
        return {
            "answer": NO_INFO_MESSAGE,
            "sources": [],
            "source_details": [],
            "chunks_used": len(relevant),
            "found": False,
            "provider": provider,
            "fallback_used": fallback_used,
        }
    details = _source_details(relevant)
    return {
        "answer": text,
        "sources": [detail["id"] for detail in details],
        "source_details": details,
        "chunks_used": len(relevant),
        "found": True,
        "provider": provider,
        "fallback_used": fallback_used,
    }


def _user_prompt(question: str, contexts: list[str]) -> str:
    joined = "\n\n---\n\n".join(contexts)
    return f"Context:\n{joined}\n\nQuestion: {question}"


async def answer_question(
    question: str,
    system_prompt: str | None = None,
) -> dict[str, Any]:
    matches, relevant = await _retrieve(question)
    if not relevant:
        return _no_match_result()

    reply = await _call_llm(
        question,
        [match[0] for match in with_same_source_context(matches, relevant)],
        system_prompt or DEFAULT_SYSTEM_PROMPT,
    )
    result = reply if isinstance(reply, LLMResult) else LLMResult(text=str(reply), provider="unknown")
    return _final_result(result.text, relevant, result.provider, result.fallback_used)


# Longest text that could still turn out to be the NOT_FOUND marker ("NOT_FOUND." plus spaces).
_HOLD_BACK = len(NOT_FOUND_MARKER) + 4


async def stream_answer(question: str, system_prompt: str) -> AsyncIterator[dict[str, Any]]:
    """Events {"type": "delta", "text"} then one {"type": "done", "result"} (same dict as
    answer_question). The first characters are held back until they cannot be the NOT_FOUND
    marker, so a "not in the rules" reply is never shown as text. LLMUnavailable (before any
    text), RetrievalUnavailable and EmbeddingsUnavailable propagate to the caller."""
    matches, relevant = await _retrieve(question)
    if not relevant:
        yield {"type": "done", "result": _no_match_result()}
        return
    user = _user_prompt(question, [match[0] for match in with_same_source_context(matches, relevant)])
    text = ""
    released = 0
    provider, fallback_used = "unknown", False
    async for piece in build_llm_chain(get_settings()).stream(system=system_prompt, user=user):
        provider, fallback_used = piece.provider, piece.fallback_used
        text += piece.text
        if released == 0 and len(text.strip()) <= _HOLD_BACK and NOT_FOUND_MARKER.startswith(text.strip().strip(".!*` ").upper()):
            continue  # could still be NOT_FOUND
        if released < len(text):
            yield {"type": "delta", "text": text[released:]}
            released = len(text)
    result = _final_result(text.strip(), relevant, provider, fallback_used)
    if result["found"] and released < len(text):
        yield {"type": "delta", "text": text[released:]}
    yield {"type": "done", "result": result}
