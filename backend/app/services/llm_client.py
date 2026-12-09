"""Native Gemini client via the official google-genai SDK.

Retries transient failures with backoff and raises typed LLMUnavailable /
LLMEmptyResponse so callers can fall back to deterministic logic. Prompt and
response text are never logged.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_RETRIES = 2
_BACKOFF_BASE = 0.5

_TERMINAL_FINISH_REASONS = {
    "SAFETY",
    "MAX_TOKENS",
    "OTHER",
    "RECITATION",
    "BLOCKLIST",
    "PROHIBITED_CONTENT",
    "NO_CANDIDATES",
}


class LLMUnavailable(RuntimeError):
    """Raised when the LLM cannot produce a usable answer."""


class LLMEmptyResponse(LLMUnavailable):
    """Raised when Gemini returns no usable text (block, truncation, etc.)."""


def _finish_reason_name(response: Any) -> str:
    try:
        reason = response.candidates[0].finish_reason
        return str(getattr(reason, "name", reason)).upper()
    except (IndexError, AttributeError):
        return "NO_CANDIDATES"


async def _generate(*, system: str, user: str, json_mode: bool) -> str:
    from google import genai
    from google.genai import types

    settings = get_settings()
    if not settings.gemini_api_key:
        raise LLMUnavailable("gemini_not_configured")

    client = genai.Client(api_key=settings.gemini_api_key)
    config = types.GenerateContentConfig(
        temperature=0.2,
        max_output_tokens=1024,
        system_instruction=system,
    )
    if json_mode:
        config.response_mime_type = "application/json"

    last_reason = "unknown"
    for attempt in range(_RETRIES + 1):
        try:
            response = await client.aio.models.generate_content(
                model=settings.gemini_model,
                contents=user,
                config=config,
            )
        except Exception as exc:
            logger.error("Gemini API Error: %s", exc)
            last_reason = f"{type(exc).__name__}: {exc}"
            if attempt < _RETRIES:
                await asyncio.sleep(_BACKOFF_BASE * 2**attempt)
                continue
            raise LLMUnavailable(f"Gemini API Error: {last_reason}") from exc

        reason = _finish_reason_name(response)
        if reason in _TERMINAL_FINISH_REASONS:
            raise LLMEmptyResponse(f"gemini_{reason.lower()}")

        text = (response.text or "").strip()
        if not text:
            raise LLMEmptyResponse("gemini_empty_text")
        return text

    raise LLMUnavailable(f"Gemini API Error: {last_reason}")


async def chat_text(system: str, user: str) -> str:
    return await _generate(system=system, user=user, json_mode=False)


async def chat_json(system: str, user: str) -> dict[str, Any]:
    raw = await _generate(system=system, user=user, json_mode=True)
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMUnavailable("gemini_invalid_json") from exc
    if not isinstance(parsed, dict):
        raise LLMUnavailable("gemini_json_not_object")
    return parsed
