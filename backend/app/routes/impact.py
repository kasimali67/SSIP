"""GET /api/impact (feature `impact`): latest evaluation results and system status."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.schemas.impact import ImpactResponse
from app.services.impact import impact

router = APIRouter(prefix="/api/impact", tags=["impact"])


@router.get("", response_model=ImpactResponse)
async def get_impact(settings: Annotated[Settings, Depends(get_settings)]) -> ImpactResponse:
    if not settings.feature_enabled("impact"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The Impact page is not switched on.")
    return await impact(settings)
