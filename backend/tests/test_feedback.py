"""Answer feedback: stored in audit_log without personal data, counted per language,
and switched off with the feature flag."""
from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.db import reset_engine_cache
from app.main import app
from app.services.retrieval import reset_retriever_cache


@pytest.fixture
def feedback_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    db = tmp_path / "feedback.db"
    env = {
        "APP_PROFILE": "demo",
        "FEATURE_PRESET": "round2",
        "AUTH_MODE": "mock",
        "SQLITE_PATH": str(db),
        "KB_DIR": str(tmp_path / "kb"),
        "CHECKLISTS_DIR": str(tmp_path / "checklists"),
        "INDEX_DIR": str(tmp_path / "index"),
        "DEMO_CACHE_DIR": str(tmp_path / "demo_cache"),
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()
    yield db
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()


def rows(db: Path) -> list[Any]:
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.connect() as connection:
        result = connection.execute(text("select action, profile_id, metadata from audit_log")).all()
    engine.dispose()
    return list(result)


def test_feedback_is_stored_without_personal_data_and_counted(feedback_env: Path) -> None:
    with TestClient(app) as client:
        first = client.post(
            "/api/feedback",
            json={"helpful": True, "language": "gu", "provider": "groq", "found": True, "source_ids": ["checklists/ration-card.md"]},
        )
        second = client.post("/api/feedback", json={"helpful": False, "language": "gu", "provider": "saved_demo"})
        third = client.post("/api/feedback", json={"helpful": True, "language": "hi"})
        summary = client.get("/api/feedback/summary").json()

    assert [first.status_code, second.status_code, third.status_code] == [201, 201, 201]
    stored = rows(feedback_env)
    assert [row.action for row in stored] == ["answer_feedback"] * 3
    assert all(row.profile_id is None for row in stored)
    assert set(json.loads(stored[0].metadata)) == {"helpful", "language", "provider", "found", "source_ids"}
    assert summary == {
        "total": 3,
        "helpful": 2,
        "not_helpful": 1,
        "by_language": {"gu": {"helpful": 1, "not_helpful": 1}, "hi": {"helpful": 1, "not_helpful": 0}},
    }


def test_feedback_rejects_extra_fields_such_as_question_text(feedback_env: Path) -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/feedback", json={"helpful": True, "language": "en", "question": "my Aadhaar number is 1234"}
        )
    assert response.status_code == 422
    assert response.json()["code"] == 422


def test_feedback_is_off_in_the_round1_preset(feedback_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEATURE_PRESET", "round1")
    get_settings.cache_clear()
    with TestClient(app) as client:
        response = client.post("/api/feedback", json={"helpful": True, "language": "en"})
    assert response.status_code == 404
    assert response.json()["message"] == "Answer feedback is not switched on."
