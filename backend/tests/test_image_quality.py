"""Photo quality check: synthetic images only (no real documents)."""
from __future__ import annotations

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.image_quality import InvalidImage, assess_image


def _document_photo() -> np.ndarray:
    """A white card with printed lines on a grey table, at phone-camera resolution."""
    photo = np.full((2400, 3200, 3), 120, np.uint8)
    cv2.rectangle(photo, (400, 500), (2800, 1900), (250, 250, 250), thickness=-1)
    for row, text in enumerate(["SPECIMEN CARD", "Specimen Kumar Patel", "DOB 15/08/1990", "0000 0000 4321"]):
        cv2.putText(photo, text, (520, 750 + row * 280), cv2.FONT_HERSHEY_SIMPLEX, 4.0, (20, 20, 20), 9, cv2.LINE_AA)
    return photo


def _jpeg(image: np.ndarray) -> bytes:
    return cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()


def test_sharp_well_lit_photo_passes() -> None:
    report = assess_image(_jpeg(_document_photo()))
    assert report.ok and report.issues == []
    assert report.blur_score > 60


def test_blurred_photo_is_flagged() -> None:
    report = assess_image(_jpeg(cv2.GaussianBlur(_document_photo(), (0, 0), 6)))
    assert "blurry" in report.issues and not report.ok


def test_dark_photo_is_flagged() -> None:
    report = assess_image(_jpeg((_document_photo() * 0.25).astype(np.uint8)))
    assert "too_dark" in report.issues


def test_washed_out_photo_is_flagged() -> None:
    washed = cv2.convertScaleAbs(_document_photo(), alpha=0.3, beta=200)
    assert "too_bright" in assess_image(_jpeg(washed)).issues


def test_score_does_not_depend_on_resolution() -> None:
    photo = _document_photo()
    small = cv2.resize(photo, (1600, 1200), interpolation=cv2.INTER_AREA)
    assert assess_image(_jpeg(small)).ok and assess_image(_jpeg(photo)).ok


@pytest.mark.parametrize("payload", [b"", b"not an image at all"])
def test_invalid_payload_is_rejected(payload: bytes) -> None:
    with pytest.raises(InvalidImage):
        assess_image(payload)


def test_quality_endpoint_reports_issues() -> None:
    blurred = _jpeg(cv2.GaussianBlur(_document_photo(), (0, 0), 6))
    response = TestClient(app).post(
        "/api/image/quality",
        files={"file": ("photo.jpg", blurred, "image/jpeg")},
        headers={"Authorization": "Bearer mock_demo_token_12345"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False and "blurry" in body["issues"]
    assert set(body) == {"ok", "blur_score", "brightness", "issues"}


def test_quality_endpoint_rejects_non_images() -> None:
    response = TestClient(app).post(
        "/api/image/quality",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers={"Authorization": "Bearer mock_demo_token_12345"},
    )
    assert response.status_code == 415
    assert set(response.json()) == {"code", "message", "details"}
