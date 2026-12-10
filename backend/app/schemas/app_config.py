"""Public app configuration: profile, preset and resolved feature flags (no secrets)."""
from __future__ import annotations

from pydantic import BaseModel

from app.core.config import AppProfile, FeaturePreset


class PublicConfig(BaseModel):
    profile: AppProfile
    preset: FeaturePreset
    features: dict[str, bool]
