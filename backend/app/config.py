"""Compatibility module.

Settings now live in ``app.core.config``. This module re-exports them so that
existing imports of ``app.config`` keep working. New code should import from
``app.core.config`` directly.
"""
from app.core.config import (
    AppEnv,
    AppProfile,
    AuthMode,
    DigiLockerMode,
    FeaturePreset,
    LLMProvider,
    Settings,
    get_settings,
)

__all__ = [
    "AppEnv",
    "AppProfile",
    "AuthMode",
    "DigiLockerMode",
    "FeaturePreset",
    "LLMProvider",
    "Settings",
    "get_settings",
]
