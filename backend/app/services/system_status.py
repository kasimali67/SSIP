"""GET /health payload: profile, preset and the active provider per part.

Reports names and booleans only, never key values or URLs with credentials.
"""
from __future__ import annotations

from typing import Any

from app.core.config import AppProfile, Settings
from app.services import demo_cache
from app.services.llm import build_llm_chain
from app.services.speech import sarvam_speech_enabled


async def system_status(settings: Settings) -> dict[str, Any]:
    from app.services.ocr.providers import active_ocr_providers
    from app.services.retrieval import get_retriever

    full = settings.app_profile is AppProfile.FULL
    chain = build_llm_chain(settings)
    retriever = get_retriever(settings)
    try:
        index_size = await retriever.size()
    except Exception:  # noqa: BLE001 - health must never fail
        index_size = None
    try:
        ocr_active = active_ocr_providers()
    except Exception:  # noqa: BLE001
        ocr_active = []

    return {
        "status": "ok",
        "env": settings.app_env.value,
        "profile": settings.app_profile.value,
        "preset": settings.feature_preset.value,
        "providers": {
            "database": "sqlite" if settings.uses_sqlite else "postgres",
            "retrieval": retriever.name,
            "llm": chain.active_provider,
            "llm_chain": [provider.name for provider in chain.providers] + ["saved_demo"],
            "llm_configured": {provider.name: provider.configured for provider in chain.providers},
            "translation": "sarvam" if settings.effective_rag_strategy == "translate" else "llm_direct",
            "speech": "sarvam" if sarvam_speech_enabled(settings) else "browser",
            "ocr": ocr_active,
            "ocr_chain": settings.effective_ocr_chain,
            "auth": settings.effective_auth_mode.value,
            "records": f"digilocker_{settings.digilocker_mode.value}",
        },
        "embeddings_model": settings.embeddings_model,
        "index_size": index_size,
        "demo_cache_entries": demo_cache.count(settings),
        "demo_offline": settings.demo_offline,
        "shows_demo_data": settings.shows_demo_data,
        "full_profile": full,
    }
