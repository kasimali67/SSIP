"""The OCR deskew step straightens a tilted page in both directions (and leaves a straight one alone)."""
from __future__ import annotations

import cv2
import numpy as np
import pytest

from app.services.ocr_engine import _deskew, skew_angle


def _page(tilt: float) -> np.ndarray:
    """A light page with a dark card outline and text bars, tilted by `tilt` degrees (CCW > 0)."""
    page = np.full((600, 900), 235, dtype=np.uint8)
    cv2.rectangle(page, (100, 100), (800, 500), 60, 3)
    for y in range(160, 460, 60):
        cv2.rectangle(page, (160, y), (640, y + 22), 30, -1)
    matrix = cv2.getRotationMatrix2D((450, 300), tilt, 1.0)
    return cv2.warpAffine(page, matrix, (900, 600), flags=cv2.INTER_CUBIC, borderValue=235)


@pytest.mark.parametrize("tilt", [-8.0, -4.0, 3.0, 7.0])
def test_tilted_page_comes_out_straight(tilt: float) -> None:
    tilted = _page(tilt)
    assert abs(skew_angle(tilted)) > 2.0
    assert abs(skew_angle(_deskew(tilted))) < 0.6


def test_straight_page_is_not_rotated() -> None:
    page = _page(0.0)
    assert abs(skew_angle(page)) < 0.1
    assert np.array_equal(_deskew(page), page)


def test_blank_page_has_no_angle() -> None:
    assert skew_angle(np.full((50, 50), 255, dtype=np.uint8)) == 0.0
