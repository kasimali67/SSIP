"""Central settings.

Every adapter reads its mode from here, so moving from mock to live is a
.env change, never an application-code change. Production guards make it
impossible to boot with demo/mock adapters when APP_ENV=production.
"""
from __future__ import annotations

from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class AppEnv(str, Enum):
    DEVELOPMENT = "development"
    DEMO = "demo"
    PRODUCTION = "production"


class AppProfile(str, Enum):
    """Which implementation set the factories pick (see docs/ARCHITECTURE.md, Profiles side by side)."""

    DEMO = "demo"  # round 1: SQLite, local vector index, no database server needed
    FULL = "full"  # round 2: Supabase Postgres + pgvector, Sarvam, Supabase Auth


class FeaturePreset(str, Enum):
    ROUND1 = "round1"
    ROUND2 = "round2"


class LLMProvider(str, Enum):
    GEMINI = "gemini"
    GROQ = "groq"
    OPENAI_COMPATIBLE = "openai_compatible"  # LLM_BASE_URL / LLM_API_KEY / LLM_MODEL
    NONE = "none"


class AuthMode(str, Enum):
    MOCK = "mock"
    SUPABASE = "supabase"


class DigiLockerMode(str, Enum):
    SANDBOX = "sandbox"
    LIVE = "live"


# Features that can be switched by preset or by a FEATURE_<NAME> override.
# The premium UI and the language picker are always on and are not flags.
ROUND1_FEATURES: tuple[str, ...] = (
    "camera_upload",
    "chat",
    "read_aloud",
    "checklist",
    "demo_mode",
)
ROUND2_FEATURES: tuple[str, ...] = (
    "eligibility",
    "feedback",
    "pdf_prefill",
    "tracker",
    "pwa",
    "streaming",
    "sarvam_voice",
    "impact",
    "supabase_login",
)
ALL_FEATURES: tuple[str, ...] = ROUND1_FEATURES + ROUND2_FEATURES


class Settings(BaseSettings):
    # env_ignore_empty: a line like "GROQ_MODEL=" in .env means "use the default".
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    app_env: AppEnv = AppEnv.DEVELOPMENT
    # The same dev server is reached as localhost or 127.0.0.1; both are allowed.
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Profile and feature preset (one setting each switches round 1 -> round 2)
    app_profile: AppProfile = AppProfile.DEMO
    feature_preset: FeaturePreset = FeaturePreset.ROUND1

    # Per-feature overrides: unset follows the preset, true/false forces it.
    feature_camera_upload: bool | None = None
    feature_chat: bool | None = None
    feature_read_aloud: bool | None = None
    feature_checklist: bool | None = None
    feature_demo_mode: bool | None = None
    feature_eligibility: bool | None = None
    feature_feedback: bool | None = None
    feature_pdf_prefill: bool | None = None
    feature_tracker: bool | None = None
    feature_pwa: bool | None = None
    feature_streaming: bool | None = None
    feature_sarvam_voice: bool | None = None
    feature_impact: bool | None = None
    feature_supabase_login: bool | None = None

    # Database. full profile: DATABASE_URL (Supabase Postgres, postgresql+asyncpg).
    # demo profile: a SQLite file (SQLITE_PATH, relative to backend/), unless
    # DATABASE_URL itself is a sqlite URL.
    database_url: str = ""
    sqlite_path: str = "data/enigmadoc_demo.db"
    db_ssl_required: bool = False
    db_transaction_pooler: bool = False  # True only for Supabase port 6543

    # Auth. Unset: full profile with SUPABASE_URL -> supabase, otherwise mock.
    auth_mode: AuthMode | None = None
    mock_user_id: str = "00000000-0000-4000-8000-000000000001"
    supabase_url: str = ""
    supabase_key: str = ""
    supabase_jwt_secret: str = ""  # legacy HS256 projects only

    # OCR (ordered fallback chain). Unset: the profile default (see effective_ocr_chain).
    ocr_provider_chain: list[str] | None = None
    ocr_timeout_seconds: float = 40.0  # per provider; Gemini vision may need a second model
    google_application_credentials: str = ""
    tesseract_cmd: str = ""
    tesseract_langs: str = "eng+hin+guj"

    # LLM chain: LLM_PRIMARY -> LLM_FALLBACK -> saved demo outputs
    llm_primary: LLMProvider = LLMProvider.GEMINI
    llm_fallback: LLMProvider = LLMProvider.GROQ
    llm_timeout_seconds: float = 15.0
    llm_retries: int = 1  # extra attempts per provider on transient errors

    # Gemini (native google-genai client)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_vision_model: str = ""  # empty -> GEMINI_MODEL
    # Gemini 3.x thinking level (minimal|low|medium|high); empty sends none (2.5 models).
    gemini_thinking_level: str = "low"
    # Retry model when GEMINI_MODEL is overloaded (503) or times out; empty = retry the same model.
    gemini_fallback_model: str = "gemini-3.5-flash"

    # Retrieval. Multilingual 384-d model (same dimension as the pgvector column).
    embeddings_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embeddings_cache_dir: str = "data/models"  # git-ignored; keeps the demo working offline
    rag_top_k: int = 5
    rag_max_distance: float = 0.75  # cosine distance; chunks further away are ignored
    # Keep only chunks within this distance of the best match (unset/empty in .env = default;
    # a large value such as 1 disables it).
    rag_relative_margin: float | None = 0.08
    kb_dir: str = "data/kb"
    # Optional extra folder of notes to index. The old demo checklists were retired in Phase 7
    # (now test fixtures in tests/fixtures/checklists); a missing folder is skipped.
    checklists_dir: str = "data/checklists"
    index_dir: str = "data/index"

    # Saved demo outputs: used when every LLM provider fails (or there is no internet).
    demo_cache_dir: str = "data/demo_cache"
    demo_cache_record: bool = False  # true -> successful live answers are written to the cache
    # Rehearsal switch (scripts/start-demo.ps1 -Offline): no live AI provider is called, so
    # answers come from the saved demo outputs and document reading uses the local fallbacks.
    demo_offline: bool = False

    # Groq (OpenAI-compatible; base URL from console.groq.com/docs/openai)
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-120b"

    # Any other OpenAI-compatible endpoint (OpenRouter, xAI, ...): provider "openai_compatible"
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek/deepseek-chat"

    # Translation / transliteration (Sarvam AI)
    sarvam_api_key: str = ""
    sarvam_translate_url: str = "https://api.sarvam.ai/translate"
    sarvam_transliterate_url: str = "https://api.sarvam.ai/transliterate"
    sarvam_translate_model: str = "mayura:v1"
    sarvam_translate_mode: str = "formal"
    # Speech (full profile). Models from docs.sarvam.ai, checked 2026-12-10.
    sarvam_stt_url: str = "https://api.sarvam.ai/speech-to-text"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_url: str = "https://api.sarvam.ai/text-to-speech"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"
    # "translate": answer in English, then Sarvam translates. "native": the LLM answers
    # directly in the user's language (LLM-direct). Unset: demo -> native,
    # full -> translate when a Sarvam key is set, otherwise native.
    rag_output_strategy: str | None = None

    # Logging (JSON lines with request ids; never personal data)
    log_level: str = "INFO"

    # Abuse protection (Phase 6). Per client IP, sliding one-minute window, in memory
    # (one process). 0 disables a limit.
    rate_limit_ocr_per_minute: int = 10
    rate_limit_rag_per_minute: int = 30
    # Uploads: largest accepted document photo/PDF, in megabytes.
    max_upload_mb: float = 10.0
    # Identical (question, language, service) answers are reused for this long; 0 disables.
    answer_cache_seconds: int = 600
    answer_cache_max_entries: int = 256

    # DigiLocker
    digilocker_mode: DigiLockerMode = DigiLockerMode.SANDBOX
    sandbox_consent_url: str = "http://localhost:3000/digilocker/consent"
    digilocker_client_id: str = ""
    digilocker_client_secret: str = ""
    digilocker_redirect_uri: str = "http://localhost:3000/verify"
    digilocker_authorize_url: str = ""
    digilocker_token_url: str = ""
    digilocker_api_base: str = ""
    digilocker_eaadhaar_path: str = ""

    @model_validator(mode="after")
    def _guard_environment(self) -> Settings:
        if self.app_env is AppEnv.PRODUCTION:
            if self.app_profile is AppProfile.DEMO:
                raise ValueError("APP_PROFILE=demo is forbidden when APP_ENV=production")
            if self.effective_auth_mode is AuthMode.MOCK:
                raise ValueError("AUTH_MODE=mock is forbidden when APP_ENV=production")
            if self.digilocker_mode is DigiLockerMode.SANDBOX:
                raise ValueError("DIGILOCKER_MODE=sandbox is forbidden when APP_ENV=production")
            if "demo_fixture" in self.effective_ocr_chain:
                raise ValueError("The demo_fixture OCR provider is forbidden in production")
            if self.demo_offline:
                raise ValueError("DEMO_OFFLINE is forbidden when APP_ENV=production")
        if self.app_profile is AppProfile.FULL and not self.database_url:
            raise ValueError("DATABASE_URL is required when APP_PROFILE=full")
        if self.auth_mode is AuthMode.SUPABASE and not self.supabase_url:
            raise ValueError("SUPABASE_URL is required when AUTH_MODE=supabase")
        if self.rag_output_strategy not in {None, "translate", "native"}:
            raise ValueError("RAG_OUTPUT_STRATEGY must be 'translate' or 'native'")
        return self

    @property
    def effective_auth_mode(self) -> AuthMode:
        """Explicit AUTH_MODE wins; otherwise Supabase in the full profile once SUPABASE_URL is set."""
        if self.auth_mode is not None:
            return self.auth_mode
        if self.app_profile is AppProfile.FULL and self.supabase_url:
            return AuthMode.SUPABASE
        return AuthMode.MOCK

    @property
    def effective_ocr_chain(self) -> list[str]:
        """Explicit OCR_PROVIDER_CHAIN wins; otherwise the profile default (docs/ARCHITECTURE.md)."""
        if self.ocr_provider_chain is not None:
            return list(self.ocr_provider_chain)
        chain = ["gemini_vision", "tesseract"]
        if self.app_profile is AppProfile.FULL:
            chain.insert(0, "google_vision")
        if self.app_env is not AppEnv.PRODUCTION:
            chain.append("demo_fixture")
        return chain

    @property
    def effective_rag_strategy(self) -> str:
        """"translate" needs a Sarvam key; without one it falls back to LLM-direct ("native")."""
        if not self.sarvam_api_key:
            return "native"
        if self.rag_output_strategy is not None:
            return self.rag_output_strategy
        return "translate" if self.app_profile is AppProfile.FULL else "native"

    def backend_path(self, relative: str) -> Path:
        path = Path(relative)
        return path if path.is_absolute() else BACKEND_ROOT / path

    @property
    def shows_demo_data(self) -> bool:
        """True whenever any response could contain simulated data."""
        return (
            self.digilocker_mode is DigiLockerMode.SANDBOX
            or "demo_fixture" in self.effective_ocr_chain
            or self.app_profile is AppProfile.DEMO
        )

    @property
    def features(self) -> dict[str, bool]:
        """Every feature flag resolved: an explicit FEATURE_<NAME> wins over the preset."""
        preset_on = set(ROUND1_FEATURES)
        if self.feature_preset is FeaturePreset.ROUND2:
            preset_on |= set(ROUND2_FEATURES)
        resolved: dict[str, bool] = {}
        for name in ALL_FEATURES:
            override: bool | None = getattr(self, f"feature_{name}")
            resolved[name] = (name in preset_on) if override is None else override
        return resolved

    def feature_enabled(self, name: str) -> bool:
        if name not in ALL_FEATURES:
            raise KeyError(f"Unknown feature flag: {name}")
        return self.features[name]

    @property
    def effective_database_url(self) -> str:
        """URL the engine uses for the active profile."""
        if self.app_profile is AppProfile.FULL or self.database_url.startswith("sqlite"):
            return self.database_url
        return f"sqlite+aiosqlite:///{self.backend_path(self.sqlite_path).as_posix()}"

    @property
    def uses_sqlite(self) -> bool:
        return self.effective_database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
