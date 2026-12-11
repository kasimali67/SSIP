"""Phase 6.4: the 10-minute answer cache (question, language, service)."""
from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db import reset_engine_cache
from app.main import app
from app.services.answer_cache import AnswerCache
from app.services.i18n import Language, LocalizedAnswer
from app.services.llm import LLMUnavailable
from app.services.llm.gemini import GeminiProvider
from app.services.llm.openai_compatible import OpenAICompatibleProvider
from app.services.retrieval import reset_retriever_cache

BACKEND = Path(__file__).resolve().parents[1]


def answer(provider: str = "groq", language: Language = Language.EN) -> LocalizedAnswer:
    return LocalizedAnswer(answer="Form 49A.", sources=["a.md"], language=language, translation_status="skipped", provider=provider)


def test_entries_expire_and_the_oldest_is_dropped_first(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANSWER_CACHE_SECONDS", "600")
    monkeypatch.setenv("ANSWER_CACHE_MAX_ENTRIES", "2")
    get_settings.cache_clear()
    settings = get_settings()
    now = [0.0]
    cache = AnswerCache(clock=lambda: now[0])

    cache.put(settings, "How do I apply for PAN?", None, answer())
    assert cache.get(settings, "  how do I apply for PAN ", Language.EN, None) is not None  # normalised
    assert cache.get(settings, "How do I apply for PAN?", Language.HI, None) is None  # other language
    assert cache.get(settings, "How do I apply for PAN?", Language.EN, "pan-apply") is None  # other service
    now[0] = 601
    assert cache.get(settings, "How do I apply for PAN?", Language.EN, None) is None  # expired

    for question in ("one", "two", "three"):
        cache.put(settings, question, None, answer())
    assert len(cache) == 2 and cache.get(settings, "one", Language.EN, None) is None
    get_settings.cache_clear()


def test_saved_demo_replays_are_never_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANSWER_CACHE_SECONDS", "600")
    get_settings.cache_clear()
    cache = AnswerCache()
    cache.put(get_settings(), "q", None, answer(provider="saved_demo"))
    assert len(cache) == 0
    get_settings.cache_clear()


@pytest.fixture
def cache_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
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
        "ANSWER_CACHE_SECONDS": "600",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    async def groq_down(self: OpenAICompatibleProvider, **kwargs: Any) -> str:
        raise LLMUnavailable("groq_error:ConnectError")

    monkeypatch.setattr(OpenAICompatibleProvider, "generate", groq_down)
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()
    yield
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()


def test_second_identical_question_reuses_the_answer_without_an_ai_call(cache_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    async def generate(self: GeminiProvider, **kwargs: Any) -> str:
        calls.append(1)
        return "Apply online with Form 49A."

    monkeypatch.setattr(GeminiProvider, "generate", generate)
    question = {"question": "How do I apply for a PAN card?", "language": "en"}
    with TestClient(app) as client:
        first = client.post("/api/rag/query", json=question).json()
        second = client.post("/api/rag/query", json={**question, "question": "how do I apply for a PAN card"}).json()
        other_service = client.post("/api/rag/query", json={**question, "service_id": "pan-apply"}).json()
        hindi = client.post("/api/rag/query", json={**question, "language": "hi"}).json()
    assert first["cached"] is False and second["cached"] is True
    assert second["answer"] == first["answer"] and second["provider"] == "gemini"  # original provider kept
    assert other_service["cached"] is False and hindi["cached"] is False
    assert len(calls) == 3  # first, other service, Hindi; the repeat made no AI call


def test_invalid_service_id_is_refused(cache_env: None) -> None:
    with TestClient(app) as client:
        response = client.post("/api/rag/query", json={"question": "PAN?", "language": "en", "service_id": "../etc"})
    assert response.status_code == 422
