import asyncio
import io

import cv2
import numpy as np

from app.schemas.ocr import OcrExtractResponse, OcrField
from app.services.ocr import run_ocr
from app.services.structuring import structure_document


def _clear_buffer(buffer: io.BytesIO) -> None:
    try:
        buffer.seek(0)
        buffer.truncate(0)
    finally:
        buffer.close()


def skew_angle(gray: np.ndarray) -> float:
    """Angle in degrees (-45..45] that cv2.getRotationMatrix2D needs to straighten the page.

    minAreaRect wants (x, y) points; np.where gives (row, col), so the columns are swapped
    first (feeding (row, col) mirrors the angle and doubled the skew instead of removing it).
    OpenCV's angle convention changed across versions, so the result is folded into
    (-45, 45] instead of relying on one convention.
    """
    rows, cols = np.where(gray < 200)
    if rows.shape[0] < 10:
        return 0.0
    points = np.column_stack((cols, rows)).astype(np.float32)
    angle = float(cv2.minAreaRect(points)[-1])
    while angle > 45:
        angle -= 90.0
    while angle <= -45:
        angle += 90.0
    return angle


def _deskew(gray: np.ndarray) -> np.ndarray:
    angle = skew_angle(gray)
    if abs(angle) < 0.1:
        return gray
    height, width = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
    return cv2.warpAffine(
        gray,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def _enhance_contrast(gray: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def _preprocess(buffer: io.BytesIO) -> bytes:
    encoded = np.frombuffer(buffer.getvalue(), dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("Unsupported or corrupt image data")
    processed = _enhance_contrast(_deskew(image))
    success, output = cv2.imencode(".png", processed)
    if not success:
        raise ValueError("Failed to encode preprocessed image")
    return output.tobytes()


async def extract_fields(image_bytes: bytes) -> OcrExtractResponse:
    if not image_bytes:
        raise ValueError("Empty image payload")

    buffer = io.BytesIO(image_bytes)
    try:
        png_bytes = await asyncio.to_thread(_preprocess, buffer)
        ocr_text = await run_ocr(png_bytes)
        document = await structure_document(ocr_text)
        return OcrExtractResponse(
            name=OcrField(
                value=document.name.value, confidence=document.name.confidence
            ),
            dob=OcrField(
                value=document.dob.value, confidence=document.dob.confidence
            ),
            id_number=OcrField(
                value=document.id_masked.value,
                confidence=document.id_masked.confidence,
            ),
            gender=OcrField(
                value=document.gender.value, confidence=document.gender.confidence
            ),
            ocr_provider=document.ocr_provider,
            extraction_method=document.extraction_method,
            is_demo=document.is_demo,
        )
    finally:
        _clear_buffer(buffer)
