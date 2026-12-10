"""POST /api/ocr/extract - read an uploaded ID/certificate photo into masked fields."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_current_user
from app.core.uploads import read_image_upload
from app.db import get_session
from app.models.audit_log import AuditLog
from app.schemas.ocr import OcrExtractResponse
from app.services.ocr import OcrUnavailable
from app.services.ocr_engine import extract_fields
from app.services.profiles import ensure_profile

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


@router.post(
    "/extract",
    response_model=OcrExtractResponse,
    dependencies=[Depends(rate_limit("ocr", "rate_limit_ocr_per_minute"))],
)
async def extract_ocr(
    file: Annotated[UploadFile, File()],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> OcrExtractResponse:
    # Auth goes through the profile's auth adapter (mock in demo, Supabase JWT in full).
    # Size and type are checked before anything is decoded (413 / 415 / 400).
    image_bytes = await read_image_upload(file, int(settings.max_upload_mb * 1024 * 1024))

    try:
        result = await extract_fields(image_bytes)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image payload",
        ) from exc
    except OcrUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="We could not read this photo. Retake it in good light.",
        ) from exc

    await ensure_profile(session, user)
    session.add(
        AuditLog(
            profile_id=None if user.is_mock else uuid.UUID(user.id),
            action="ocr_extract",
            metadata_={
                "name_confidence": result.name.confidence,
                "dob_confidence": result.dob.confidence,
                "id_number_confidence": result.id_number.confidence,
                "ocr_provider": result.ocr_provider,
            },
        )
    )
    await session.commit()
    return result
