"""Compatibility facade over the LLM chain (app.services.llm).

Existing callers keep using chat_text / chat_json; they now go through the
Gemini -> Groq chain instead of Gemini only. New code that needs to report the
provider uses chat_text_result / chat_json_result.
"""
from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.services.llm import LLMEmptyResponse, LLMResult, LLMUnavailable, build_llm_chain

__all__ = [
    "LLMEmptyResponse",
    "LLMUnavailable",
    "chat_json",
    "chat_json_result",
    "chat_text",
    "chat_text_result",
]


async def chat_text_result(system: str, user: str) -> LLMResult:
    return await build_llm_chain(get_settings()).generate(system=system, user=user)


async def chat_json_result(system: str, user: str) -> tuple[dict[str, Any], LLMResult]:
    return await build_llm_chain(get_settings()).generate_json(system=system, user=user)


async def chat_text(system: str, user: str) -> str:
    return (await chat_text_result(system, user)).text


async def chat_json(system: str, user: str) -> dict[str, Any]:
    parsed, _ = await chat_json_result(system, user)
    return parsed
