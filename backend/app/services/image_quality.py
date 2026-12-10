"""Photo quality check before reading a document (blur and brightness).

Blur: variance of the Laplacian on a grayscale copy resized to a fixed width, so the score
does not depend on the camera's resolution. Brightness: mean gray level (0-255).
Thresholds are starting values checked against the synthetic test images in
tests/test_image_quality.py; they are not calibrated on real phone photos yet.
The image is processed in memory only and never stored or logged.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np

ANALYSIS_WIDTH = 1000
BLUR_THRESHOLD = 60.0  # Laplacian variance below this -> "blurry"
DARK_THRESHOLD = 60.0  # mean gray level below this -> "too_dark"
BRIGHT_THRESHOLD = 240.0  # mean gray level above this -> "too_bright" (a clean white card is ~223)
MAX_IMAGE_BYTES = 10 * 1024 * 1024

QualityIssue = Literal["blurry", "too_dark", "too_bright"]


class InvalidImage(ValueError):
    """The upload is empty, too large or not a decodable image."""


@dataclass(frozen=True)
class QualityReport:
    blur_score: float
    brightness: float
    issues: list[QualityIssue]

    @property
    def ok(self) -> bool:
        return not self.issues


def _decode_gray(image_bytes: bytes) -> np.ndarray:
    if not image_bytes:
        raise InvalidImage("empty_image")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise InvalidImage("image_too_large")
    gray = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if gray is None or gray.size == 0:
        raise InvalidImage("undecodable_image")
    return gray


def _resize_to_width(gray: np.ndarray, width: int = ANALYSIS_WIDTH) -> np.ndarray:
    height, current = gray.shape[:2]
    if current == width:
        return gray
    scale = width / float(current)
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    return cv2.resize(gray, (width, max(1, round(height * scale))), interpolation=interpolation)


def assess_image(image_bytes: bytes) -> QualityReport:
    gray = _resize_to_width(_decode_gray(image_bytes))
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    issues: list[QualityIssue] = []
    if blur_score < BLUR_THRESHOLD:
        issues.append("blurry")
    if brightness < DARK_THRESHOLD:
        issues.append("too_dark")
    elif brightness > BRIGHT_THRESHOLD:
        issues.append("too_bright")
    return QualityReport(blur_score=round(blur_score, 1), brightness=round(brightness, 1), issues=issues)
