"""answer_in_language: LLM-direct (demo), Sarvam translate (full) and its LLM-direct fallback."""
from __future__ import annotations

import asyncio
from typing import Any

from app.core.config import AppProfile, Settings
from app.services.i18n import (
    NOT_FOUND_MESSAGES,
    Language,
    TranslationResult,
    answer_in_language,
)


class RecordingAnswerFn:
    def __init__(self, *, found: bool = True) -> None:
        self.calls: list[tuple[str, str]] = []
        self._found = found

    async def __call__(self, question: str, system_prompt: str) -> dict[str, Any]:
        self.calls.append((question, system_prompt))
        language = "Gujarati" if "Write the answer in Gujarati" in system_prompt else "English"
        return {
            "answer": f"answer in {language}",
            "sources": ["kb/ration.md"],
            "source_details": [{"id": "kb/ration.md", "title": "Ration", "url": "https://x.gov.in"}],
            "found": self._found,
            "provider": "gemini",
            "fallback_used": False,
        }


class FakeTranslator:
    name = "sarvam"

    def __init__(self, status: str) -> None:
        self.status = status
        self.calls = 0

    async def translate(self, text: str, source: Language, target: Language) -> TranslationResult:
        self.calls += 1
        if self.status == "success":
            return TranslationResult(f"GU({text})", "success")
        return TranslationResult(text, "failed")  # type: ignore[arg-type]


def test_native_strategy_asks_the_llm_in_the_users_language_without_translating() -> None:
    answer_fn, translator = RecordingAnswerFn(), FakeTranslator("success")
    result = asyncio.run(
        answer_in_language("રેશન કાર્ડ?", Language.GU, translator=translator, answer_fn=answer_fn, strategy="native")
    )
    assert answer_fn.calls[0][0] == "રેશન કાર્ડ?"  # question passed as asked (multilingual retrieval)
    assert "Write the answer in Gujarati" in answer_fn.calls[0][1]
    assert translator.calls == 0
    assert result.answer == "answer in Gujarati" and result.translation_status == "success"
    assert result.provider == "gemini" and result.fallback_used is False
    assert result.source_details[0]["url"] == "https://x.gov.in"


def test_translate_strategy_uses_sarvam_on_the_english_answer() -> None:
    answer_fn, translator = RecordingAnswerFn(), FakeTranslator("success")
    result = asyncio.run(
        answer_in_language("રેશન?", Language.GU, translator=translator, answer_fn=answer_fn, strategy="translate")
    )
    assert "Write the answer in English" in answer_fn.calls[0][1]
    assert result.answer == "GU(answer in English)" and result.translator == "sarvam"
    assert result.fallback_used is False


def test_translate_strategy_falls_back_to_llm_direct_when_sarvam_fails() -> None:
    answer_fn, translator = RecordingAnswerFn(), FakeTranslator("failed")
    result = asyncio.run(
        answer_in_language("રેશન?", Language.GU, translator=translator, answer_fn=answer_fn, strategy="translate")
    )
    assert len(answer_fn.calls) == 2 and "Write the answer in Gujarati" in answer_fn.calls[1][1]
    assert result.answer == "answer in Gujarati"
    assert result.fallback_used is True and result.translator == "llm_direct"


def test_not_found_answer_is_the_localized_message_and_nothing_is_translated() -> None:
    answer_fn, translator = RecordingAnswerFn(found=False), FakeTranslator("success")
    result = asyncio.run(
        answer_in_language("હવામાન?", Language.GU, translator=translator, answer_fn=answer_fn, strategy="translate")
    )
    assert result.found is False and result.answer == NOT_FOUND_MESSAGES[Language.GU]
    assert translator.calls == 0


def test_effective_strategy_per_profile() -> None:
    db = "postgresql+asyncpg://u:p@localhost/db"
    assert Settings(_env_file=None).effective_rag_strategy == "native"  # type: ignore[call-arg]
    full = Settings(_env_file=None, app_profile=AppProfile.FULL, database_url=db)  # type: ignore[call-arg]
    assert full.effective_rag_strategy == "native"  # no Sarvam key -> LLM-direct
    full_sarvam = Settings(_env_file=None, app_profile=AppProfile.FULL, database_url=db, sarvam_api_key="k")  # type: ignore[call-arg]
    assert full_sarvam.effective_rag_strategy == "translate"
