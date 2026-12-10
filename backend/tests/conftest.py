"""Test-wide safety net: no real network calls from pytest.

backend/.env may hold real API keys. Every test runs with the real async HTTP
transport and the real Gemini SDK client disabled, so a missing mock fails loudly
instead of spending free-tier quota. httpx.MockTransport and FastAPI's TestClient
are unaffected.
"""
from __future__ import annotations

from typing import Any

import httpx
import pytest

from app.core.rate_limit import get_limiter
from app.services.answer_cache import get_answer_cache
from app.services.llm import LLMUnavailable
from app.services.llm.gemini import GeminiProvider


@pytest.fixture(autouse=True)
def _no_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    async def blocked_transport(self: Any, request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"real network disabled in tests: {request.url.host}", request=request)

    def blocked_gemini_client(self: GeminiProvider) -> Any:
        if self._client is not None:  # injected fake client
            return self._client
        raise LLMUnavailable("gemini_real_client_disabled_in_tests")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", blocked_transport)
    monkeypatch.setattr(GeminiProvider, "_get_client", blocked_gemini_client)


@pytest.fixture(autouse=True)
def _fresh_rate_limits_and_answer_cache() -> None:
    """Per-IP limits and the answer cache are process-wide; every test starts empty."""
    get_limiter().reset()
    get_answer_cache().clear()
