"""Settings skeleton: profiles, feature presets and per-feature overrides."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import (
    ALL_FEATURES,
    ROUND1_FEATURES,
    ROUND2_FEATURES,
    AppEnv,
    AppProfile,
    FeaturePreset,
    LLMProvider,
    Settings,
)


def make(**kwargs: object) -> Settings:
    """Settings that ignore the developer's backend/.env file."""
    return Settings(_env_file=None, **kwargs)  # type: ignore[call-arg]


def test_defaults_are_demo_round1_with_gemini_then_groq() -> None:
    s = make()
    assert s.app_profile is AppProfile.DEMO
    assert s.feature_preset is FeaturePreset.ROUND1
    assert s.llm_primary is LLMProvider.GEMINI
    assert s.llm_fallback is LLMProvider.GROQ
    assert s.groq_base_url == "https://api.groq.com/openai/v1"


def test_round1_preset_shows_only_round1_features() -> None:
    flags = make(feature_preset=FeaturePreset.ROUND1).features
    assert set(flags) == set(ALL_FEATURES)
    assert all(flags[name] for name in ROUND1_FEATURES)
    assert not any(flags[name] for name in ROUND2_FEATURES)


def test_round2_preset_shows_everything() -> None:
    flags = make(feature_preset=FeaturePreset.ROUND2).features
    assert all(flags.values())


def test_explicit_override_beats_preset_both_ways() -> None:
    s = make(feature_preset=FeaturePreset.ROUND1, feature_impact=True, feature_read_aloud=False)
    assert s.feature_enabled("impact") is True
    assert s.feature_enabled("read_aloud") is False
    s2 = make(feature_preset=FeaturePreset.ROUND2, feature_pwa=False)
    assert s2.feature_enabled("pwa") is False
    assert s2.feature_enabled("eligibility") is True


def test_env_override_and_empty_value_means_follow_preset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEATURE_PRESET", "round1")
    monkeypatch.setenv("FEATURE_STREAMING", "true")
    monkeypatch.setenv("FEATURE_CHAT", "")  # empty -> unset -> preset decides
    s = make()
    assert s.feature_enabled("streaming") is True
    assert s.feature_enabled("chat") is True


def test_unknown_feature_name_is_an_error() -> None:
    with pytest.raises(KeyError):
        make().feature_enabled("does_not_exist")


def test_full_profile_requires_database_url() -> None:
    with pytest.raises(ValidationError):
        make(app_profile=AppProfile.FULL)
    s = make(app_profile=AppProfile.FULL, database_url="postgresql+asyncpg://u:p@localhost/db")
    assert s.effective_database_url == "postgresql+asyncpg://u:p@localhost/db"


def test_demo_profile_uses_sqlite_file_under_backend() -> None:
    s = make(database_url="postgresql+asyncpg://u:p@localhost/db")
    url = s.effective_database_url
    assert url.startswith("sqlite+aiosqlite:///")
    assert url.endswith("/data/enigmadoc_demo.db")


def test_production_forbids_demo_profile() -> None:
    with pytest.raises(ValidationError, match="APP_PROFILE=demo"):
        make(app_env=AppEnv.PRODUCTION, auth_mode="supabase", supabase_url="https://x.supabase.co",
             digilocker_mode="live", app_profile=AppProfile.DEMO,
             database_url="postgresql+asyncpg://u:p@localhost/db")
