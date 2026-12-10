"""Gemini via the official google-genai SDK (text and vision)."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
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

    def _attempt_models(self) -> list[str]:
        """Model per attempt. With GEMINI_FALLBACK_MODEL set, the retry goes to that model
        (an overloaded model often stays overloaded for minutes); otherwise the same model."""
        fallback = self._settings.gemini_fallback_model
        retries = max(self._settings.llm_retries, 0)
        if fallback and fallback != self._model and retries > 0:
            return [self._model, fallback] + [fallback] * (retries - 1)
        return [self._model] * (retries + 1)

    def _get_client(self) -> Any:
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._settings.gemini_api_key)
        return self._client

    def _config(self, system: str, json_mode: bool) -> Any:
        from google.genai import types

        config = types.GenerateContentConfig(temperature=0.2, max_output_tokens=2048, system_instruction=system)
        if self._settings.gemini_thinking_level:
            config.thinking_config = types.ThinkingConfig(thinking_level=self._settings.gemini_thinking_level)
        if json_mode:
            config.response_mime_type = "application/json"
        return config

    async def stream(self, *, system: str, user: str) -> AsyncIterator[str]:
        """Text in pieces via `client.aio.models.generate_content_stream` (google-genai; usage
        `async for chunk in await ...`, checked in the installed SDK 2026-12-10). The fallback
        model is tried only if the first one fails before sending any text; each piece must
        arrive within LLM_TIMEOUT_SECONDS."""
        if not self.configured:
            raise LLMUnavailable("gemini_not_configured")
        config = self._config(system, False)
        client = self._get_client()
        timeout = self._settings.llm_timeout_seconds
        last_reason = "unknown"
        models = list(dict.fromkeys(self._attempt_models()))  # each model once
        for model in models:
            sent_any = False
            try:
                iterator = (await asyncio.wait_for(
                    client.aio.models.generate_content_stream(model=model, contents=user, config=config), timeout=timeout
                )).__aiter__()
                while True:
                    try:
                        chunk = await asyncio.wait_for(iterator.__anext__(), timeout=timeout)
                    except StopAsyncIteration:
                        break
                    reason = _finish_reason_name(chunk) if getattr(chunk, "candidates", None) else ""
                    if reason in _TERMINAL_FINISH_REASONS and reason != "NO_CANDIDATES":
                        raise LLMEmptyResponse(f"gemini_{reason.lower()}")
                    piece = getattr(chunk, "text", None) or ""
                    if piece:
                        sent_any = True
                        yield piece
            except LLMUnavailable:
                raise
            except Exception as exc:  # noqa: BLE001 - SDK/network errors
                code = getattr(exc, "code", None)
                last_reason = type(exc).__name__ + (f":{code}" if isinstance(code, int) else "")
                logger.warning("gemini_stream_error model=%s reason=%s", model, last_reason,
                               extra={"reason": last_reason, "model": model})
                if sent_any:
                    raise LLMUnavailable(f"gemini_stream_interrupted:{last_reason}") from exc
                continue
            if not sent_any:
                raise LLMEmptyResponse("gemini_empty_stream")
            return
        raise LLMUnavailable(f"gemini_error:{last_reason}")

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
        attempts = self._attempt_models()
        for attempt, model in enumerate(attempts):
            try:
                response = await asyncio.wait_for(
                    client.aio.models.generate_content(model=model, contents=contents, config=config),
                    timeout=self._settings.llm_timeout_seconds,
                )
            except Exception as exc:  # noqa: BLE001 - any SDK/network error is retryable once
                code = getattr(exc, "code", None)  # google-genai APIError: HTTP status (429, 503, ...)
                last_reason = type(exc).__name__ + (f":{code}" if isinstance(code, int) else "")
                logger.warning("gemini_error model=%s reason=%s", model, last_reason,
                               extra={"reason": last_reason, "model": model})
                is_last = attempt == len(attempts) - 1
                # A timeout already cost the full budget: retry only on a different model.
                timed_out = isinstance(exc, asyncio.TimeoutError | TimeoutError)
                if not is_last and not (timed_out and attempts[attempt + 1] == model):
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
