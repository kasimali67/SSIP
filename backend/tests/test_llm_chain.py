"""LLM adapters (mocked HTTP / fake SDK client) and the fallback chain."""
from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from app.core.config import LLMProvider as ProviderName
from app.core.config import Settings
from app.services.llm import (
    ImageInput,
    LLMChain,
    LLMEmptyResponse,
    LLMUnavailable,
    build_llm_chain,
    parse_json_object,
)
from app.services.llm.gemini import GeminiProvider
from app.services.llm.openai_compatible import OpenAICompatibleProvider


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, llm_retries=1, **kwargs)  # type: ignore[call-arg]


def groq(handler: Any, **settings: object) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(
        name="groq",
        base_url="https://api.groq.com/openai/v1",
        api_key="test-key",
        model="openai/gpt-oss-120b",
        settings=make(**settings),
        transport=httpx.MockTransport(handler),
    )


def ok(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}, "finish_reason": "stop"}]})


def test_openai_compatible_sends_documented_request_and_reads_answer() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return ok('{"a": 1}')

    text = asyncio.run(groq(handler).generate(system="sys", user="question", json_mode=True))
    assert text == '{"a": 1}'
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["model"] == "openai/gpt-oss-120b"
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert [m["role"] for m in seen["body"]["messages"]] == ["system", "user"]


def test_openai_compatible_retries_rate_limit_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(429) if calls["n"] == 1 else ok("answer")

    assert asyncio.run(groq(handler).generate(system="s", user="u")) == "answer"
    assert calls["n"] == 2


def test_openai_compatible_does_not_retry_auth_errors() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(401, json={"error": "bad key"})

    with pytest.raises(LLMUnavailable, match="http_401"):
        asyncio.run(groq(handler).generate(system="s", user="u"))
    assert calls["n"] == 1


def test_openai_compatible_truncated_answer_is_empty_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "half"}, "finish_reason": "length"}]})

    with pytest.raises(LLMEmptyResponse):
        asyncio.run(groq(handler).generate(system="s", user="u"))


def test_openai_compatible_without_key_is_not_configured() -> None:
    provider = OpenAICompatibleProvider(name="groq", base_url="https://x", api_key="", model="m", settings=make())
    assert provider.configured is False
    with pytest.raises(LLMUnavailable, match="not_configured"):
        asyncio.run(provider.generate(system="s", user="u"))


class FakeGeminiClient:
    def __init__(self, response: Any) -> None:
        self.calls: list[dict[str, Any]] = []

        async def generate_content(**kwargs: Any) -> Any:
            self.calls.append(kwargs)
            if isinstance(response, Exception):
                raise response
            return response

        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))


def gemini_response(text: str, reason: str = "STOP") -> Any:
    return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name=reason))])


def test_gemini_provider_returns_text_and_passes_image_part() -> None:
    client = FakeGeminiClient(gemini_response("hello"))
    provider = GeminiProvider(make(gemini_model="gemini-test"), client=client)
    text = asyncio.run(provider.generate(system="s", user="u", json_mode=True, image=ImageInput(b"png-bytes")))
    assert text == "hello"
    call = client.calls[0]
    assert call["model"] == "gemini-test"
    assert call["config"].response_mime_type == "application/json"
    assert len(call["contents"]) == 2  # image part + prompt


def test_gemini_safety_block_is_empty_response() -> None:
    provider = GeminiProvider(make(), client=FakeGeminiClient(gemini_response("", "SAFETY")))
    with pytest.raises(LLMEmptyResponse, match="safety"):
        asyncio.run(provider.generate(system="s", user="u"))


def test_gemini_network_error_becomes_unavailable_after_retry() -> None:
    client = FakeGeminiClient(ConnectionError("offline"))
    provider = GeminiProvider(make(), client=client)
    with pytest.raises(LLMUnavailable):
        asyncio.run(provider.generate(system="s", user="u"))
    assert len(client.calls) == 2  # one retry


def test_gemini_timeout_is_not_retried_on_the_same_model() -> None:
    client = FakeGeminiClient(TimeoutError())
    provider = GeminiProvider(make(gemini_fallback_model=""), client=client)
    with pytest.raises(LLMUnavailable, match="TimeoutError"):
        asyncio.run(provider.generate(system="s", user="u"))
    assert len(client.calls) == 1  # a timeout hands over to the next provider at once


def test_gemini_retry_uses_fallback_model_after_overload_or_timeout() -> None:
    for error in (RuntimeError("503 UNAVAILABLE"), TimeoutError()):
        client = FakeGeminiClient(error)
        provider = GeminiProvider(make(gemini_model="main", gemini_fallback_model="spare"), client=client)
        with pytest.raises(LLMUnavailable):
            asyncio.run(provider.generate(system="s", user="u"))
        assert [call["model"] for call in client.calls] == ["main", "spare"]


def test_gemini_fallback_model_answer_is_returned() -> None:
    calls: list[str] = []

    async def generate_content(**kwargs: Any) -> Any:
        calls.append(kwargs["model"])
        if kwargs["model"] == "main":
            raise RuntimeError("503 UNAVAILABLE")
        return gemini_response("from spare")

    client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    provider = GeminiProvider(make(gemini_model="main", gemini_fallback_model="spare"), client=client)
    assert asyncio.run(provider.generate(system="s", user="u")) == "from spare"
    assert calls == ["main", "spare"]


def test_gemini_sends_thinking_level_unless_disabled() -> None:
    client = FakeGeminiClient(gemini_response("hi"))
    asyncio.run(GeminiProvider(make(), client=client).generate(system="s", user="u"))
    assert client.calls[0]["config"].thinking_config.thinking_level.lower() == "low"

    plain = FakeGeminiClient(gemini_response("hi"))
    asyncio.run(GeminiProvider(make(gemini_thinking_level=""), client=plain).generate(system="s", user="u"))
    assert plain.calls[0]["config"].thinking_config is None


class StubProvider:
    def __init__(self, name: str, *, answer: str | None = None, configured: bool = True) -> None:
        self.name = name
        self._answer = answer
        self._configured = configured
        self.calls = 0

    @property
    def configured(self) -> bool:
        return self._configured

    async def generate(self, **_: Any) -> str:
        self.calls += 1
        if self._answer is None:
            raise LLMUnavailable(f"{self.name}_down")
        return self._answer


def test_chain_uses_primary_when_it_works() -> None:
    primary, fallback = StubProvider("gemini", answer="from gemini"), StubProvider("groq", answer="from groq")
    result = asyncio.run(LLMChain([primary, fallback]).generate(system="s", user="u"))
    assert (result.text, result.provider, result.fallback_used) == ("from gemini", "gemini", False)
    assert fallback.calls == 0


def test_chain_falls_back_and_reports_it() -> None:
    primary, fallback = StubProvider("gemini"), StubProvider("groq", answer="from groq")
    result = asyncio.run(LLMChain([primary, fallback]).generate(system="s", user="u"))
    assert (result.text, result.provider, result.fallback_used) == ("from groq", "groq", True)
    assert primary.calls == 1


def test_chain_skips_unconfigured_primary_and_marks_fallback() -> None:
    primary = StubProvider("gemini", answer="never", configured=False)
    result = asyncio.run(LLMChain([primary, StubProvider("groq", answer="ok")]).generate(system="s", user="u"))
    assert result.provider == "groq" and result.fallback_used is True
    assert primary.calls == 0


def test_chain_raises_when_everything_fails() -> None:
    with pytest.raises(LLMUnavailable, match="all_llm_providers_failed"):
        asyncio.run(LLMChain([StubProvider("gemini"), StubProvider("groq")]).generate(system="s", user="u"))


def test_chain_json_parses_fenced_object() -> None:
    chain = LLMChain([StubProvider("gemini", answer='```json\n{"name": "X"}\n```')])
    parsed, result = asyncio.run(chain.generate_json(system="s", user="u"))
    assert parsed == {"name": "X"} and result.provider == "gemini"


def test_parse_json_object_rejects_lists() -> None:
    with pytest.raises(LLMUnavailable):
        parse_json_object("[1, 2]", "groq")


def test_factory_builds_gemini_then_groq_and_reports_active_provider() -> None:
    chain = build_llm_chain(make(groq_api_key="k"))
    assert [p.name for p in chain.providers] == ["gemini", "groq"]
    assert chain.active_provider == "groq"  # gemini has no key in this test
    swapped = build_llm_chain(make(llm_primary=ProviderName.OPENAI_COMPATIBLE, llm_fallback=ProviderName.NONE))
    assert [p.name for p in swapped.providers] == ["openai_compatible"]
    assert swapped.active_provider == "none"


def test_demo_offline_builds_empty_chains_that_fail_fast() -> None:
    from app.services.llm import build_vision_chain

    settings = make(gemini_api_key="k", groq_api_key="k", demo_offline=True)
    chain = build_llm_chain(settings)
    assert chain.providers == [] and chain.active_provider == "none"
    assert build_vision_chain(settings).providers == []
    with pytest.raises(LLMUnavailable):
        asyncio.run(chain.generate(system="s", user="u"))


def test_demo_offline_is_refused_in_production() -> None:
    with pytest.raises(ValueError, match="DEMO_OFFLINE"):
        make(
            app_env="production",
            app_profile="full",
            database_url="postgresql+asyncpg://u@h/db",
            auth_mode="supabase",
            supabase_url="https://example.supabase.co",
            digilocker_mode="live",
            ocr_provider_chain=["gemini_vision"],
            demo_offline=True,
        )
