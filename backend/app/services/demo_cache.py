"""Saved demo outputs: real answers recorded once, replayed when every LLM provider fails.

Files: DEMO_CACHE_DIR/<key>.json (default backend/data/demo_cache/). The key is a hash of
the normalised question and the language, so the same question in another language is a
different entry. Recording happens only when DEMO_CACHE_RECORD=true (Phase 4 records the
demo story). A replayed answer is always reported as provider "saved_demo" with
fallback_used=true, and the UI labels it "saved demo result".
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.services.i18n import Language, LocalizedAnswer

logger = logging.getLogger(__name__)

SAVED_PROVIDER = "saved_demo"


def normalise_question(question: str) -> str:
    text = unicodedata.normalize("NFC", question).casefold()
    text = re.sub(r"[\s​-‍]+", " ", text)
    return text.strip(" ?.!।")


def cache_key(question: str, language: Language) -> str:
    return hashlib.sha256(f"{language.value}|{normalise_question(question)}".encode()).hexdigest()[:24]


def _path(settings: Settings, key: str) -> Path:
    return settings.backend_path(settings.demo_cache_dir) / f"{key}.json"


def lookup(settings: Settings, question: str, language: Language) -> LocalizedAnswer | None:
    path = _path(settings, cache_key(question, language))
    if not path.exists():
        return None
    try:
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        answer = data["answer"]
        return LocalizedAnswer(
            answer=str(answer["answer"]),
            sources=list(answer.get("sources", [])),
            language=language,
            translation_status=answer.get("translation_status", "skipped"),
            provider=SAVED_PROVIDER,
            fallback_used=True,
            found=bool(answer.get("found", True)),
            source_details=tuple(answer.get("source_details", ())),
            translator=str(answer.get("translator", "llm_direct")),
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logger.warning("demo_cache_unreadable", extra={"reason": type(exc).__name__})
        return None


def store(settings: Settings, question: str, result: LocalizedAnswer) -> Path:
    """Write a live answer (question text included: demo questions only, no personal data)."""
    path = _path(settings, cache_key(question, result.language))
    path.parent.mkdir(parents=True, exist_ok=True)
    answer = asdict(result)
    answer["language"] = result.language.value
    answer["source_details"] = list(result.source_details)
    payload = {
        "question": question,
        "language": result.language.value,
        "recorded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "recorded_provider": result.provider,
        "answer": answer,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def count(settings: Settings) -> int:
    directory = settings.backend_path(settings.demo_cache_dir)
    return len(list(directory.glob("*.json"))) if directory.exists() else 0
