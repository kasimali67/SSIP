"""Phase 6.3: per-IP rate limits on document reading and answers; upload size and type checks."""
from __future__ import annotations

import asyncio
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import get_settings
from app.core.rate_limit import SlidingWindowLimiter
from app.core.uploads import sniff_image_type
from app.main import app


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def limits(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RATE_LIMIT_OCR_PER_MINUTE", "2")
    monkeypatch.setenv("RATE_LIMIT_RAG_PER_MINUTE", "3")
    monkeypatch.setenv("MAX_UPLOAD_MB", "0.01")  # about 10 KB
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_sliding_window_allows_the_limit_then_waits() -> None:
    now = [1000.0]
    limiter = SlidingWindowLimiter(clock=lambda: now[0])

    async def run() -> list[float | None]:
        results = [await limiter.check("ocr:1.2.3.4", 2) for _ in range(3)]
        now[0] += 61
        results.append(await limiter.check("ocr:1.2.3.4", 2))
        results.append(await limiter.check("ocr:5.6.7.8", 2))  # another client is not affected
        return results

    first, second, third, after_window, other = asyncio.run(run())
    assert first is None and second is None
    assert third is not None and 0 < third <= 60
    assert after_window is None and other is None


def test_disabled_limit_never_blocks() -> None:
    limiter = SlidingWindowLimiter()
    assert all(asyncio.run(limiter.check("rag:x", 0)) is None for _ in range(50))


def test_rag_endpoint_returns_429_with_retry_after(limits: None) -> None:
    with TestClient(app) as client:
        # Invalid language: the request is refused by validation after the limiter counted it.
        statuses = [client.post("/api/rag/query", json={"question": "hi", "language": "xx"}).status_code for _ in range(3)]
        blocked = client.post("/api/rag/query", json={"question": "hi", "language": "xx"})
    assert statuses == [422, 422, 422]
    body = blocked.json()
    assert blocked.status_code == 429 and body["code"] == 429
    assert body["message"].startswith("Too many requests")
    assert body["details"]["limit_per_minute"] == 3 and int(blocked.headers["Retry-After"]) >= 1


def test_ocr_refuses_wrong_type_renamed_file_and_oversized_upload(limits: None) -> None:
    with TestClient(app) as client:
        pdf = client.post("/api/ocr/extract", files={"file": ("doc.pdf", b"%PDF-1.4 ...", "application/pdf")})
        renamed = client.post("/api/image/quality", files={"file": ("photo.png", b"not really a png", "image/png")})
        big = client.post("/api/image/quality", files={"file": ("big.png", png_bytes() + b"\0" * 20_000, "image/png")})
        ok = client.post("/api/image/quality", files={"file": ("small.png", png_bytes(), "image/png")})
    assert pdf.status_code == 415 and pdf.json()["message"] == "Please choose a JPG, PNG or WebP photo."
    assert renamed.status_code == 415
    assert big.status_code == 413 and big.json()["details"]["max_mb"] == 0.0
    assert ok.status_code == 200


def test_ocr_rate_limit(limits: None) -> None:
    with TestClient(app) as client:
        codes = [
            client.post("/api/ocr/extract", files={"file": ("doc.pdf", b"%PDF", "application/pdf")}).status_code
            for _ in range(3)
        ]
    assert codes == [415, 415, 429]


def test_sniff_image_type() -> None:
    assert sniff_image_type(png_bytes()) == "image/png"
    assert sniff_image_type(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert sniff_image_type(b"RIFF\0\0\0\0WEBPVP8 ") == "image/webp"
    assert sniff_image_type(b"%PDF-1.7") is None
