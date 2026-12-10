"""GET /api/config returns the resolved feature flags and never a secret."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import ALL_FEATURES, FeaturePreset, Settings, get_settings
from app.main import app


def _settings(**kwargs: object) -> Settings:
    return Settings(_env_file=None, gemini_api_key="secret-gemini", groq_api_key="secret-groq", **kwargs)  # type: ignore[call-arg]


def test_config_reports_round1_preset_without_secrets() -> None:
    app.dependency_overrides[get_settings] = lambda: _settings(feature_preset=FeaturePreset.ROUND1)
    try:
        response = TestClient(app).get("/api/config")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()
    assert body["profile"] == "demo"
    assert body["preset"] == "round1"
    assert set(body["features"]) == set(ALL_FEATURES)
    assert body["features"]["chat"] is True
    assert body["features"]["impact"] is False
    assert "secret" not in response.text


def test_config_override_beats_preset() -> None:
    app.dependency_overrides[get_settings] = lambda: _settings(
        feature_preset=FeaturePreset.ROUND2, feature_pwa=False
    )
    try:
        body = TestClient(app).get("/api/config").json()
    finally:
        app.dependency_overrides.clear()
    assert body["features"]["pwa"] is False
    assert body["features"]["eligibility"] is True
