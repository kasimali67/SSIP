"""Phase 6.2: streamed answers (SSE) with provider fallback, NOT_FOUND handling and the
saved demo answers. No real network: providers are mocked."""
from __future__ import annotations

import asyncio
import json
import shutil
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db import reset_engine_cache
from app.main import app
from app.services.llm import LLMUnavailable
from app.services.llm.chain import LLMChain
from app.services.llm.gemini import GeminiProvider
from app.services.llm.openai_compatible import OpenAICompatibleProvider
from app.services.retrieval import reset_retriever_cache

BACKEND = Path(__file__).resolve().parents[1]


# ── Provider and chain ──────────────────────────────────────────────


def test_openai_compatible_stream_parses_server_sent_chunks() -> None:
    body = (
        'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"Aadhaar "}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"card."}}]}\n\n'
        "data: [DONE]\n\n"
    )
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["payload"] = json.loads(request.content)
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    provider = OpenAICompatibleProvider(
        name="groq", base_url="https://example.test/v1", api_key="k", model="m",
        settings=get_settings(), transport=httpx.MockTransport(handler),
    )

    async def collect() -> list[str]:
        return [piece async for piece in provider.stream(system="s", user="u")]

    assert asyncio.run(collect()) == ["Aadhaar ", "card."]
    assert seen["payload"]["stream"] is True


class FakeProvider:
    def __init__(self, name: str, pieces: list[str], fail_after: int | None = None) -> None:
        self.name = name
        self._pieces = pieces
        self._fail_after = fail_after

    @property
    def configured(self) -> bool:
        return True

    async def generate(self, **kwargs: Any) -> str:
        return "".join(self._pieces)

    async def stream(self, *, system: str, user: str) -> AsyncIterator[str]:
        for index, piece in enumerate(self._pieces):
            if self._fail_after is not None and index >= self._fail_after:
                raise LLMUnavailable(f"{self.name}_down")
            yield piece
        if self._fail_after is not None and self._fail_after >= len(self._pieces):
            raise LLMUnavailable(f"{self.name}_down")


def test_chain_stream_falls_back_only_before_the_first_piece() -> None:
    async def collect(chain: LLMChain) -> list[tuple[str, str, bool]]:
        return [(p.text, p.provider, p.fallback_used) async for p in chain.stream(system="s", user="u")]

    chain = LLMChain([FakeProvider("gemini", ["x"], fail_after=0), FakeProvider("groq", ["a", "b"])])
    assert asyncio.run(collect(chain)) == [("a", "groq", True), ("b", "groq", True)]

    broken = LLMChain([FakeProvider("gemini", ["a", "b"], fail_after=1), FakeProvider("groq", ["c"])])
    with pytest.raises(LLMUnavailable):
        asyncio.run(collect(broken))


# ── Endpoint ────────────────────────────────────────────────────────


@pytest.fixture
def stream_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    shutil.copytree(BACKEND / "tests" / "fixtures" / "checklists", tmp_path / "checklists")
    env = {
        "APP_PROFILE": "demo",
        "FEATURE_PRESET": "round2",
        "AUTH_MODE": "mock",
        "SQLITE_PATH": str(tmp_path / "demo.db"),
        "KB_DIR": str(tmp_path / "kb"),
        "CHECKLISTS_DIR": str(tmp_path / "checklists"),
        "INDEX_DIR": str(tmp_path / "index"),
        "DEMO_CACHE_DIR": str(tmp_path / "demo_cache"),
        "DEMO_CACHE_RECORD": "false",
        "EMBEDDINGS_CACHE_DIR": str(BACKEND / "data" / "models"),
        "GEMINI_API_KEY": "fake-gemini-key-for-tests",
        "GROQ_API_KEY": "fake-groq-key-for-tests",
        "LLM_PRIMARY": "gemini",
        "LLM_FALLBACK": "groq",
        "LLM_RETRIES": "0",
        "ANSWER_CACHE_SECONDS": "0",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    async def groq_down(self: OpenAICompatibleProvider, **kwargs: Any) -> AsyncIterator[str]:
        raise LLMUnavailable("groq_error:ConnectError")
        yield ""  # pragma: no cover - makes this an async generator

    monkeypatch.setattr(OpenAICompatibleProvider, "stream", groq_down)
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()
    yield tmp_path
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()


def gemini_pieces(pieces: list[str] | None) -> Any:
    async def stream(self: GeminiProvider, *, system: str, user: str) -> AsyncIterator[str]:
        if pieces is None:
            raise LLMUnavailable("gemini_error:ConnectError")
        for piece in pieces:
            yield piece

    return stream


def events(text: str) -> list[tuple[str, dict[str, Any]]]:
    parsed = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.split("\n"))
        parsed.append((lines["event"], json.loads(lines["data"])))
    return parsed


def test_stream_sends_pieces_then_the_final_answer(stream_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(GeminiProvider, "stream", gemini_pieces(["૧. આધાર ", "કાર્ડ\n૨. ", "ફોટો"]))
    with TestClient(app) as client:
        response = client.post("/api/rag/stream", json={"question": "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?", "language": "gu"})
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/event-stream")
    parsed = events(response.text)
    deltas = "".join(data["text"] for name, data in parsed if name == "delta")
    name, done = parsed[-1]
    assert name == "done" and done["answer"] == deltas == "૧. આધાર કાર્ડ\n૨. ફોટો"
    assert done["provider"] == "gemini" and done["found"] is True and done["sources"]


def test_stream_never_shows_the_not_found_marker(stream_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(GeminiProvider, "stream", gemini_pieces(["NOT_", "FOUND"]))
    with TestClient(app) as client:
        response = client.post("/api/rag/stream", json={"question": "How do I add a family member to my ration card?", "language": "en"})
    parsed = events(response.text)
    assert [name for name, _ in parsed] == ["done"]
    assert parsed[0][1]["found"] is False and "NOT_FOUND" not in response.text


def test_stream_replays_the_saved_demo_answer_when_providers_fail(stream_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    question = {"question": "How do I apply for a PAN card?", "language": "en"}
    monkeypatch.setenv("DEMO_CACHE_RECORD", "true")
    get_settings.cache_clear()
    monkeypatch.setattr(GeminiProvider, "stream", gemini_pieces(["Apply online ", "with Form 49A."]))
    with TestClient(app) as client:
        client.post("/api/rag/stream", json=question)

    monkeypatch.setenv("DEMO_CACHE_RECORD", "false")
    get_settings.cache_clear()
    monkeypatch.setattr(GeminiProvider, "stream", gemini_pieces(None))
    with TestClient(app) as client:
        parsed = events(client.post("/api/rag/stream", json=question).text)
        missing = events(client.post("/api/rag/stream", json={"question": "How do I renew a ration card?", "language": "en"}).text)
    assert parsed[-1][0] == "done" and parsed[-1][1]["provider"] == "saved_demo" and parsed[-1][1]["fallback_used"] is True
    assert parsed[-1][1]["answer"] == "Apply online with Form 49A."
    assert missing[-1][0] == "error" and missing[-1][1]["code"] == 503


def test_stream_is_off_in_round1(stream_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEATURE_PRESET", "round1")
    get_settings.cache_clear()
    with TestClient(app) as client:
        response = client.post("/api/rag/stream", json={"question": "voter id documents", "language": "en"})
    assert response.status_code == 404 and response.json()["code"] == 404
