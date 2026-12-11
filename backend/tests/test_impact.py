"""GET /api/impact: newest dated eval files only, no figures without a file, off in round 1."""
from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db import reset_engine_cache
from app.main import app
from app.services import impact as impact_service
from app.services.retrieval import reset_retriever_cache

RESULTS = Path(__file__).resolve().parents[1] / "eval" / "results"


@pytest.fixture
def impact_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    env = {
        "APP_PROFILE": "demo",
        "FEATURE_PRESET": "round2",
        "AUTH_MODE": "mock",
        "SQLITE_PATH": str(tmp_path / "impact.db"),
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
    yield tmp_path
    get_settings.cache_clear()
    reset_engine_cache()
    reset_retriever_cache()


def _rag(date: str, hit5: float) -> dict[str, object]:
    score = {"n": 4, "hit_at_1": 0.5, "hit_at_5": hit5, "mrr": 0.6, "correct_refusal": 1.0, "latency_ms_median": 12.0, "extra": 1}
    return {
        "meta": {"date": date, "run_at": f"{date}T00:00:00+00:00", "commit": "abc1234", "n_questions": 4,
                 "n_answerable": 3, "n_unanswerable": 1, "n_per_language": {"en": 4}, "index_chunks": 10},
        "retrieval": {"dense": {"all": score}, "blended": {"all": score, "en": score}},
        "live": {"by_language": {"all": {"n_sent": 2, "answered": 1.0, "key_fact_match": 0.5, "correct_refusal": None,
                                         "latency_ms_median": 900.0, "latency_ms_p90": 1000.0, "providers": {"groq": 2}}}},
    }


def test_newest_dated_files_are_reported(impact_env: Path) -> None:
    results = impact_env / "results"
    results.mkdir()
    (results / "2026-01-01.json").write_text(json.dumps(_rag("2026-01-01", 0.25)), encoding="utf-8")
    (results / "2026-02-01.json").write_text(json.dumps(_rag("2026-02-01", 0.75)), encoding="utf-8")
    (results / "2026-03-01-ocr-before-deskew-fix.json").write_text("{}", encoding="utf-8")
    (results / "notes.json").write_text("not json", encoding="utf-8")

    rag = impact_service.rag_evaluation(results)
    assert rag is not None and rag.date == "2026-02-01"
    assert [s.language for s in rag.blended] == ["all", "en"]
    assert rag.blended[0].hit_at_5 == 0.75
    assert rag.answers[0].key_fact_match == 0.5 and rag.answer_providers == {"groq": 2}
    assert impact_service.ocr_evaluation(results) is None  # only a non-dated OCR file exists


def test_no_files_means_no_figures(impact_env: Path) -> None:
    assert impact_service.rag_evaluation(impact_env / "missing") is None
    assert impact_service.ocr_evaluation(impact_env / "missing") is None


def test_committed_results_parse() -> None:
    rag = impact_service.rag_evaluation(RESULTS)
    ocr = impact_service.ocr_evaluation(RESULTS)
    assert rag is not None and rag.n_questions >= 100 and rag.blended
    assert ocr is not None and ocr.n_cards == 50 and ocr.scores[0].slice == "all"


def test_endpoint_returns_results_and_status(impact_env: Path) -> None:
    with TestClient(app) as client:
        response = client.get("/api/impact")
    assert response.status_code == 200
    body = response.json()
    assert body["system"]["profile"] == "demo" and body["system"]["preset"] == "round2"
    assert body["rag"]["n_questions"] >= 100
    assert "key" not in json.dumps(body["system"]).lower()


def test_endpoint_is_off_in_round1(impact_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEATURE_PRESET", "round1")
    get_settings.cache_clear()
    with TestClient(app) as client:
        response = client.get("/api/impact")
    assert response.status_code == 404
    assert response.json()["message"] == "The Impact page is not switched on."
