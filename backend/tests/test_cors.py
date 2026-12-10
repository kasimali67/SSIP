"""The frontend dev server is reached as localhost or 127.0.0.1; both must pass the CORS preflight."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app


@pytest.mark.parametrize("origin", ["http://localhost:3000", "http://127.0.0.1:3000"])
def test_preflight_allows_both_local_frontend_origins(origin: str) -> None:
    response = TestClient(app).options(
        "/api/rag/query",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,authorization"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_unknown_origin_is_not_allowed() -> None:
    response = TestClient(app).options(
        "/api/rag/query",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 400


def test_default_origins_come_from_settings() -> None:
    assert Settings(_env_file=None).cors_origins == ["http://localhost:3000", "http://127.0.0.1:3000"]  # type: ignore[call-arg]
