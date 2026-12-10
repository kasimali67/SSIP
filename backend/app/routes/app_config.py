"""GET /api/config: profile, feature preset and resolved feature flags for the UI."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.app_config import PublicConfig
from app.services.app_config import public_config

router = APIRouter(prefix="/api", tags=["config"])


@router.get("/config", response_model=PublicConfig)
async def get_public_config(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublicConfig:
    return public_config(settings)
