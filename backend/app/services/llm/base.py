"""LLM provider interface shared by Gemini and every OpenAI-compatible endpoint.

Prompt and response text are never logged by any provider.
"""
from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, Protocol


class LLMUnavailable(RuntimeError):
    """Raised when a provider (or the whole chain) cannot produce a usable answer."""


class LLMEmptyResponse(LLMUnavailable):
    """Raised when a provider returns no usable text (block, truncation, empty)."""


@dataclass(frozen=True)
class ImageInput:
    data: bytes
    mime_type: str = "image/png"


@dataclass(frozen=True)
class LLMResult:
    text: str
    provider: str
    fallback_used: bool = False


class LLMProvider(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    async def generate(
        self,
        *,
        system: str,
        user: str,
        json_mode: bool = False,
        image: ImageInput | None = None,
    ) -> str: ...


class StreamingLLMProvider(LLMProvider, Protocol):
    """A provider that can also yield the answer in pieces (Phase 6 streaming)."""

    def stream(self, *, system: str, user: str) -> AsyncIterator[str]: ...


def parse_json_object(raw: str, provider: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating a ```json fence around it."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMUnavailable(f"{provider}_invalid_json") from exc
    if not isinstance(parsed, dict):
        raise LLMUnavailable(f"{provider}_json_not_object")
    return parsed
