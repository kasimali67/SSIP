"""Upload checks shared by the document-reading and photo-quality endpoints.

Size: at most MAX_UPLOAD_MB (read with a cap, so a huge upload is never held in memory).
Type: JPEG, PNG or WebP, checked by the file's first bytes, not only the declared type
(a renamed file is refused). PDF is not accepted: the reading pipeline decodes images only.
"""
from __future__ import annotations

from fastapi import HTTPException, UploadFile, status

ALLOWED_IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
TYPE_MESSAGE = "Please choose a JPG, PNG or WebP photo."


def sniff_image_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def read_image_upload(file: UploadFile, max_bytes: int) -> bytes:
    """The upload's bytes, or HTTP 415 (wrong type) / 413 (too large) / 400 (empty)."""
    declared = (file.content_type or "").lower()
    if declared and declared not in ALLOWED_IMAGE_TYPES and declared != "application/octet-stream":
        await file.close()
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, TYPE_MESSAGE)
    data = await file.read(max_bytes + 1)
    await file.close()
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file is empty. Please choose a photo.")
    if len(data) > max_bytes:
        limit_mb = round(max_bytes / (1024 * 1024), 1)
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            {"message": f"The photo is too large. Please choose one under {limit_mb:g} MB.", "max_mb": limit_mb},
        )
    if sniff_image_type(data) is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, TYPE_MESSAGE)
    return data
