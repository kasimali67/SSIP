"""Builds the public configuration the frontend uses to show or hide features."""
from __future__ import annotations

from app.core.config import Settings
from app.schemas.app_config import PublicConfig


def public_config(settings: Settings) -> PublicConfig:
    """Only non-secret values: never add keys, URLs with credentials or model names here."""
    return PublicConfig(
        profile=settings.app_profile,
        preset=settings.feature_preset,
        features=settings.features,
    )
