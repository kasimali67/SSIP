"""Demo profile end to end: SQLite file, local index, LLM mocked at the provider, saved
demo outputs, and /health. Uses the real multilingual embedding model (cached)."""
from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.db import reset_engine_cache
from app.main import app
from app.services.llm import LLMUnavailable
from app.services.llm.gemini import GeminiProvider
from app.services.llm.openai_compatible import OpenAICompatibleProvider
from app.services.retrieval import reset_retriever_cache

BACKEND = Path(__file__).resolve().parents[1]
FAKE_GEMINI_KEY = "fake-gemini-key-for-tests"


@pytest.fixture
def demo_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Path]]:
    shutil.copytree(BACKEND / "tests" / "fixtures" / "checklists", tmp_path / "data" / "checklists")
    paths = {
        "db": tmp_path / "data" / "demo.db",
        "index": tmp_path / "data" / "index",
        "cache": tmp_path / "data" / "demo_cache",
    }
    env = {
        "APP_PROFILE": "demo",
        "FEATURE_PRESET": "round1",
        "AUTH_MODE": "mock",
        "DATABASE_URL": "",
        "SQLITE_PATH": str(paths["db"]),
        "KB_DIR": str(tmp_path / "data" / "kb"),
        "CHECKLISTS_DIR": str(tmp_path / "data" / "checklists"),
        "INDEX_DIR": str(paths["index"]),
        "DEMO_CACHE_DIR": str(paths["cache"]),
        "DEMO_CACHE_RECORD": "false",
        "EMBEDDINGS_CACHE_DIR": str(BACKEND / "data" / "models"),
        # Fake keys: empty values would fall back to backend/.env (env_ignore_empty).
        "GEMINI_API_KEY": FAKE_GEMINI_KEY,
        "GROQ_API_KEY": "fake-groq-key-for-tests",
        "SARVAM_API_KEY": "fake-sarvam-key-for-tests",
        "LLM_PRIMARY": "gemini",
        "LLM_FALLBACK": "groq",
        "LLM_RETRIES": "0",
        # These tests ask one question twice under different provider conditions; the
        # 10-minute answer cache (tested in test_answer_cache.py) would answer the second time.
        "ANSWER_CACHE_SECONDS": "0",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    async def groq_down(self: OpenAICompatibleProvider, **kwargs: Any) -> str:
        raise LLMUnavailable("groq_error:ConnectError")  # never a real network call

    monkeypatch.setattr(OpenAICompatibleProvider, "generate", groq_down)
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()
    yield paths
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()


def fake_gemini(answer: str | None) -> Any:
    calls: list[dict[str, Any]] = []

    async def generate(self: GeminiProvider, **kwargs: Any) -> str:
        calls.append(kwargs)
        if answer is None:
            raise LLMUnavailable("gemini_error:ConnectError")
        return answer

    generate.calls = calls  # type: ignore[attr-defined]
    return generate


def audit_rows(db: Path) -> list[Any]:
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.connect() as connection:
        rows = connection.execute(text("select action, metadata from audit_log")).all()
    engine.dispose()
    return list(rows)


def test_gujarati_question_end_to_end_in_demo_profile(demo_env: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    generate = fake_gemini("૧. જૂનું રેશન કાર્ડ (Ration Card)\n૨. સરનામાનો પુરાવો")
    monkeypatch.setattr(GeminiProvider, "generate", generate)
    with TestClient(app) as client:
        response = client.post(
            "/api/rag/query",
            json={"question": "રેશન કાર્ડ રિન્યૂ કરવા માટે કયા દસ્તાવેજો જોઈએ?", "language": "gu"},
        )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["provider"] == "gemini" and body["fallback_used"] is False and body["found"] is True
    assert body["language"] == "gu" and body["answer"].startswith("૧.")
    assert any(source.endswith("ration-card-renewal.md") for source in body["sources"])
    assert body["source_details"][0]["title"]
    prompt = generate.calls[0]
    assert "Gujarati" in prompt["system"]  # LLM-direct: answer asked in Gujarati
    assert "Context:" in prompt["user"] and "રેશન કાર્ડ" in prompt["user"]

    rows = audit_rows(demo_env["db"])
    assert [row.action for row in rows] == ["rag_query"]
    assert "રેશન" not in str(rows[0].metadata)  # no question text in the audit log


def test_off_topic_question_is_refused_without_calling_the_llm(demo_env: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    generate = fake_gemini("should not be used")
    monkeypatch.setattr(GeminiProvider, "generate", generate)
    with TestClient(app) as client:
        body = client.post("/api/rag/query", json={"question": "What is the capital of France?", "language": "en"}).json()
    assert body["found"] is False and body["provider"] == "none" and body["sources"] == []
    assert generate.calls == []


def test_provider_outage_replays_the_saved_demo_answer(demo_env: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    question = {"question": "How do I apply for a PAN card?", "language": "en"}

    # 1. Record a live answer.
    monkeypatch.setenv("DEMO_CACHE_RECORD", "true")
    get_settings.cache_clear()
    monkeypatch.setattr(GeminiProvider, "generate", fake_gemini("Apply online with Form 49A."))
    with TestClient(app) as client:
        assert client.post("/api/rag/query", json=question).json()["provider"] == "gemini"
    assert len(list(demo_env["cache"].glob("*.json"))) == 1

    # 2. Providers down: the saved answer is replayed and labelled.
    monkeypatch.setenv("DEMO_CACHE_RECORD", "false")
    get_settings.cache_clear()
    monkeypatch.setattr(GeminiProvider, "generate", fake_gemini(None))
    with TestClient(app) as client:
        replay = client.post("/api/rag/query", json={"question": "  how do I apply for a PAN card ", "language": "en"})
        missing = client.post("/api/rag/query", json={"question": "How do I renew a ration card?", "language": "en"})
    body = replay.json()
    assert replay.status_code == 200
    assert body["provider"] == "saved_demo" and body["fallback_used"] is True
    assert body["answer"] == "Apply online with Form 49A."
    assert missing.status_code == 503 and missing.json()["message"].startswith("The answer service")


def test_health_reports_demo_providers_without_secrets(demo_env: dict[str, Path]) -> None:
    with TestClient(app) as client:
        client.post("/api/rag/query", json={"question": "voter id documents", "language": "en"})
        response = client.get("/health")
    body = response.json()
    assert response.status_code == 200
    assert body["profile"] == "demo" and body["preset"] == "round1"
    providers = body["providers"]
    assert providers["database"] == "sqlite" and providers["retrieval"] == "local_index"
    assert providers["llm"] == "gemini" and providers["llm_chain"] == ["gemini", "groq", "saved_demo"]
    assert providers["translation"] == "llm_direct" and providers["speech"] == "browser"
    assert providers["auth"] == "mock"
    assert body["embeddings_model"] == "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    assert isinstance(body["index_size"], int) and body["index_size"] > 0
    assert FAKE_GEMINI_KEY not in response.text


def test_offline_rehearsal_replays_saved_answer_without_calling_providers(
    demo_env: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    question = {"question": "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?", "language": "gu"}
    monkeypatch.setenv("DEMO_CACHE_RECORD", "true")
    get_settings.cache_clear()
    monkeypatch.setattr(GeminiProvider, "generate", fake_gemini("આધાર કાર્ડ અને ફોટો."))
    with TestClient(app) as client:
        assert client.post("/api/rag/query", json=question).json()["provider"] == "gemini"

    # DEMO_OFFLINE: Gemini would answer, but must not be called.
    monkeypatch.setenv("DEMO_CACHE_RECORD", "false")
    monkeypatch.setenv("DEMO_OFFLINE", "true")
    get_settings.cache_clear()
    generate = fake_gemini("live answer: must not be used")
    monkeypatch.setattr(GeminiProvider, "generate", generate)
    with TestClient(app) as client:
        body = client.post("/api/rag/query", json=question).json()
        refused = client.post("/api/rag/query", json={"question": "What is the capital of France?", "language": "en"}).json()
        health = client.get("/health").json()
    assert body["provider"] == "saved_demo" and body["answer"] == "આધાર કાર્ડ અને ફોટો."
    assert refused["found"] is False and refused["provider"] == "none"  # refusal needs no provider
    assert generate.calls == []
    assert health["demo_offline"] is True and health["providers"]["llm"] == "none"


def test_model_reply_not_found_is_reported_as_not_found(demo_env: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    generate = fake_gemini("NOT_FOUND")
    monkeypatch.setattr(GeminiProvider, "generate", generate)
    with TestClient(app) as client:
        body = client.post(
            "/api/rag/query", json={"question": "રેશન કાર્ડમાં કુટુંબના સભ્યનું નામ કેવી રીતે ઉમેરવું?", "language": "gu"}
        ).json()
    assert len(generate.calls) == 1  # the model read the official text...
    assert "NOT_FOUND" in generate.calls[0]["system"]
    assert body["found"] is False and body["sources"] == []  # ...and found no answer: nothing cited
    assert body["provider"] == "gemini" and "NOT_FOUND" not in body["answer"]
