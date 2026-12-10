"""POST /api/image/quality - is this photo sharp and bright enough to read?"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool

from app.core.security import CurrentUser, get_current_user
from app.schemas.image_quality import ImageQualityResponse
from app.services.image_quality import MAX_IMAGE_BYTES, InvalidImage, assess_image

router = APIRouter(prefix="/api/image", tags=["image"])

_ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


@router.post("/quality", response_model=ImageQualityResponse)
async def image_quality(
    file: Annotated[UploadFile, File()],
    _user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ImageQualityResponse:
    if file.content_type not in _ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Please choose a JPG, PNG or WebP photo.")
    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    await file.close()
    try:
        report = await run_in_threadpool(assess_image, image_bytes)
    except InvalidImage as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This file is not a photo we can open.") from exc
    finally:
        del image_bytes
    return ImageQualityResponse(
        ok=report.ok, blur_score=report.blur_score, brightness=report.brightness, issues=report.issues
    )
