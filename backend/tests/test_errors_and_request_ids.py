"""Phase 6.1: one error shape {code, message, details}, request ids and JSON request logs."""
from __future__ import annotations

import json
import logging

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.request_context import JsonFormatter
from app.main import app

_boom = APIRouter()


@_boom.get("/__test/boom")
async def boom() -> None:
    raise RuntimeError("secret internal detail")


app.include_router(_boom)


def test_unknown_route_uses_the_error_shape_with_request_id() -> None:
    with TestClient(app) as client:
        response = client.get("/no/such/route")
    body = response.json()
    assert response.status_code == 404
    assert set(body) == {"code", "message", "details"} and body["code"] == 404
    assert body["details"]["request_id"] == response.headers["X-Request-ID"]


def test_validation_errors_do_not_echo_the_rejected_input() -> None:
    with TestClient(app) as client:
        response = client.post("/api/rag/query", json={"question": "x", "language": "fr"})
    body = response.json()
    assert response.status_code == 422 and body["message"] == "Request validation failed"
    assert body["details"]["errors"] and all(set(error) == {"loc", "type", "msg"} for error in body["details"]["errors"])
    assert all("input" not in error for error in body["details"]["errors"])


def test_unexpected_errors_are_generic_and_keep_the_request_id() -> None:
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/__test/boom", headers={"X-Request-ID": "test-request-0001"})
    body = response.json()
    assert response.status_code == 500 and body["code"] == 500
    assert "secret" not in response.text
    assert body["details"]["request_id"] == "test-request-0001"
    assert response.headers["X-Request-ID"] == "test-request-0001"


def test_malformed_incoming_request_id_is_replaced() -> None:
    with TestClient(app) as client:
        response = client.get("/api/config", headers={"X-Request-ID": "bad id with spaces <script>"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad id with spaces <script>"
    assert len(response.headers["X-Request-ID"]) == 32


def test_request_log_line_has_route_status_timing_and_no_query_or_ip(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("app.request")
    logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="app.request"), TestClient(app) as client:
            client.get("/api/config?name=Specimen", headers={"X-Request-ID": "test-request-0002"})
    finally:
        logger.removeHandler(caplog.handler)
    records = [record for record in caplog.records if record.name == "app.request"]
    assert records, "no request log line"
    line = json.loads(JsonFormatter().format(records[-1]))
    assert line["message"] == "request" and line["route"] == "/api/config"
    assert line["status"] == 200 and isinstance(line["duration_ms"], float)
    assert "Specimen" not in json.dumps(line) and "testclient" not in json.dumps(line)
