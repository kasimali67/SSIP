"""Any OpenAI-compatible chat-completions endpoint (Groq, OpenRouter, xAI, ...).

Groq: base URL https://api.groq.com/openai/v1, path /chat/completions,
response_format {"type": "json_object"} supported (console.groq.com/docs, checked 2026-12-10).
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import Settings
from app.services.llm.base import ImageInput, LLMEmptyResponse, LLMUnavailable

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}
_BACKOFF_BASE = 0.5


class OpenAICompatibleProvider:
    def __init__(
        self,
        *,
        name: str,
        base_url: str,
        api_key: str,
        model: str,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.name = name
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._settings = settings
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key and self._base_url and self._model)

    @property
    def model(self) -> str:
        return self._model

    def _payload(self, system: str, user: str, json_mode: bool, image: ImageInput | None) -> dict[str, Any]:
        user_content: Any = user
        if image is not None:
            encoded = base64.b64encode(image.data).decode("ascii")
            user_content = [
                {"type": "text", "text": user},
                {"type": "image_url", "image_url": {"url": f"data:{image.mime_type};base64,{encoded}"}},
            ]
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

    async def generate(
        self,
        *,
        system: str,
        user: str,
        json_mode: bool = False,
        image: ImageInput | None = None,
    ) -> str:
        if not self.configured:
            raise LLMUnavailable(f"{self.name}_not_configured")
        payload = self._payload(system, user, json_mode, image)
        headers = {"Authorization": f"Bearer {self._api_key}"}
        last_reason = "unknown"
        async with httpx.AsyncClient(timeout=self._settings.llm_timeout_seconds, transport=self._transport) as client:
            for attempt in range(self._settings.llm_retries + 1):
                try:
                    response = await client.post(f"{self._base_url}/chat/completions", json=payload, headers=headers)
                except httpx.HTTPError as exc:
                    last_reason = type(exc).__name__
                else:
                    if response.status_code == 200:
                        return self._text_from(response)
                    last_reason = f"http_{response.status_code}"
                    if response.status_code not in _RETRYABLE_STATUS:
                        break
                logger.warning("llm_provider_error provider=%s reason=%s", self.name, last_reason,
                               extra={"provider": self.name, "reason": last_reason})
                if attempt < self._settings.llm_retries:
                    await asyncio.sleep(_BACKOFF_BASE * 2**attempt)
        raise LLMUnavailable(f"{self.name}_error:{last_reason}")

    async def stream(self, *, system: str, user: str) -> AsyncIterator[str]:
        """Server-sent chat-completion chunks ("stream": true, lines "data: {...}" ending with
        "data: [DONE]"; the documented OpenAI-compatible format that Groq follows). One attempt:
        once text has been sent to the citizen a retry would repeat it."""
        if not self.configured:
            raise LLMUnavailable(f"{self.name}_not_configured")
        payload = {**self._payload(system, user, False, None), "stream": True}
        headers = {"Authorization": f"Bearer {self._api_key}"}
        sent_any = False
        try:
            async with httpx.AsyncClient(timeout=self._settings.llm_timeout_seconds, transport=self._transport) as client:
                async with client.stream("POST", f"{self._base_url}/chat/completions", json=payload, headers=headers) as response:
                    if response.status_code != 200:
                        raise LLMUnavailable(f"{self.name}_error:http_{response.status_code}")
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            choice = json.loads(data)["choices"][0]
                        except (ValueError, KeyError, IndexError, TypeError) as exc:
                            raise LLMUnavailable(f"{self.name}_bad_stream") from exc
                        piece = (choice.get("delta") or {}).get("content") or ""
                        if piece:
                            sent_any = True
                            yield piece
        except httpx.HTTPError as exc:
            raise LLMUnavailable(f"{self.name}_error:{type(exc).__name__}") from exc
        if not sent_any:
            raise LLMEmptyResponse(f"{self.name}_empty_stream")

    def _text_from(self, response: httpx.Response) -> str:
        try:
            choice = response.json()["choices"][0]
            text = str(choice["message"]["content"] or "").strip()
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMUnavailable(f"{self.name}_bad_response") from exc
        if choice.get("finish_reason") == "length" or not text:
            raise LLMEmptyResponse(f"{self.name}_empty_or_truncated")
        return text
