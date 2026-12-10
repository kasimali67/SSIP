"""Gemini via the official google-genai SDK (text and vision)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.core.config import Settings
from app.services.llm.base import ImageInput, LLMEmptyResponse, LLMUnavailable

logger = logging.getLogger(__name__)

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


def _finish_reason_name(response: Any) -> str:
    try:
        reason = response.candidates[0].finish_reason
        return str(getattr(reason, "name", reason)).upper()
    except (IndexError, AttributeError, TypeError):
        return "NO_CANDIDATES"


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings, *, model: str | None = None, client: Any | None = None) -> None:
        self._settings = settings
        self._model = model or settings.gemini_model
        self._client = client  # injected in tests; built lazily otherwise

    @property
    def configured(self) -> bool:
        return bool(self._settings.gemini_api_key) or self._client is not None

    @property
    def model(self) -> str:
        return self._model

    def _get_client(self) -> Any:
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._settings.gemini_api_key)
        return self._client

    async def generate(
        self,
        *,
        system: str,
        user: str,
        json_mode: bool = False,
        image: ImageInput | None = None,
    ) -> str:
        if not self.configured:
            raise LLMUnavailable("gemini_not_configured")
        from google.genai import types

        config = types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=2048,
            system_instruction=system,
        )
        if self._settings.gemini_thinking_level:
            # Gemini 3.x thinks before answering; "low" keeps a grounded answer fast.
            # Empty GEMINI_THINKING_LEVEL sends nothing (needed for 2.5 models).
            config.thinking_config = types.ThinkingConfig(thinking_level=self._settings.gemini_thinking_level)
        if json_mode:
            config.response_mime_type = "application/json"
        contents: Any = user
        if image is not None:
            contents = [types.Part.from_bytes(data=image.data, mime_type=image.mime_type), user]

        client = self._get_client()
        last_reason = "unknown"
        for attempt in range(self._settings.llm_retries + 1):
            try:
                response = await asyncio.wait_for(
                    client.aio.models.generate_content(model=self._model, contents=contents, config=config),
                    timeout=self._settings.llm_timeout_seconds,
                )
            except Exception as exc:  # noqa: BLE001 - any SDK/network error is retryable once
                last_reason = type(exc).__name__
                logger.warning("gemini_error", extra={"reason": last_reason})
                # A timeout already cost the full budget: hand over to the fallback at once.
                timed_out = isinstance(exc, asyncio.TimeoutError | TimeoutError)
                if attempt < self._settings.llm_retries and not timed_out:
                    await asyncio.sleep(_BACKOFF_BASE * 2**attempt)
                    continue
                raise LLMUnavailable(f"gemini_error:{last_reason}") from exc

            reason = _finish_reason_name(response)
            if reason in _TERMINAL_FINISH_REASONS:
                raise LLMEmptyResponse(f"gemini_{reason.lower()}")
            text = (getattr(response, "text", None) or "").strip()
            if not text:
                raise LLMEmptyResponse("gemini_empty_text")
            return text
        raise LLMUnavailable(f"gemini_error:{last_reason}")
