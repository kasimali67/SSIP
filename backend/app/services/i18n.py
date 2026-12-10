"""Multilingual layer: translation, transliteration, and the RAG language policy.

Retrieval needs no query translation: the embedding model is multilingual
(paraphrase-multilingual-MiniLM-L12-v2), so a Gujarati or Hindi question is embedded
as asked. The question also goes to the LLM in the citizen's own words.

Effective strategy (Settings.effective_rag_strategy):
  native    -> "LLM-direct": the LLM answers directly in the user's language from the
               English context (demo profile; full profile without a Sarvam key)
  translate -> the LLM answers in English, Sarvam Mayura translates the answer (full
               profile). If Sarvam fails, the LLM is asked again in native mode and the
               answer is marked fallback_used.
"""
from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal, Protocol

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


class Language(str, Enum):
    EN = "en"
    HI = "hi"
    GU = "gu"


_SARVAM_CODES = {Language.EN: "en-IN", Language.HI: "hi-IN", Language.GU: "gu-IN"}
_LANGUAGE_NAMES = {Language.EN: "English", Language.HI: "Hindi (हिन्दी)", Language.GU: "Gujarati (ગુજરાતી)"}
_MAX_CHUNK_CHARS = 900

TranslationStatus = Literal["success", "skipped", "failed"]


@dataclass(frozen=True)
class TranslationResult:
    text: str
    status: TranslationStatus


class Translator(Protocol):
    async def translate(self, text: str, source: Language, target: Language) -> TranslationResult: ...


class PassthroughTranslator:
    """Used when no translation key is configured. Never raises."""

    name = "llm_direct"

    async def translate(self, text: str, source: Language, target: Language) -> TranslationResult:
        return TranslationResult(text, "skipped" if source is target else "failed")


def _chunks(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?।])\s+", text.strip())
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) + 1 > _MAX_CHUNK_CHARS:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


class SarvamTranslator:
    """Sarvam Mayura (docs.sarvam.ai/api-reference-docs/text/translate, checked 2026-12-10):
    POST /translate, header api-subscription-key, max 1000 input characters for mayura:v1
    (we send chunks of at most 900)."""

    name = "sarvam"

    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._transport = transport

    async def _translate_chunk(self, client: httpx.AsyncClient, chunk: str, source: Language, target: Language) -> str:
        payload: dict[str, Any] = {
            "input": chunk,
            "source_language_code": _SARVAM_CODES[source],
            "target_language_code": _SARVAM_CODES[target],
            "model": self._settings.sarvam_translate_model,
        }
        if self._settings.sarvam_translate_mode:
            payload["mode"] = self._settings.sarvam_translate_mode
        last_error: Exception | None = None
        for _ in range(2):  # one retry
            try:
                response = await client.post(
                    self._settings.sarvam_translate_url,
                    headers={"api-subscription-key": self._settings.sarvam_api_key},
                    json=payload,
                )
                response.raise_for_status()
                return str(response.json()["translated_text"])
            except (httpx.HTTPError, KeyError, ValueError) as exc:
                last_error = exc
        raise RuntimeError("translation_failed") from last_error

    async def translate(self, text: str, source: Language, target: Language) -> TranslationResult:
        if source is target or not text.strip():
            return TranslationResult(text, "skipped")
        try:
            async with httpx.AsyncClient(timeout=15.0, transport=self._transport) as client:
                parts =[await self._translate_chunk(client, chunk, source, target) for chunk in _chunks(text)]
        except RuntimeError as exc:
            logger.warning("translation_failed", extra={"reason": type(exc.__cause__).__name__})
            return TranslationResult(text, "failed")
        return TranslationResult(" ".join(parts), "success")


def detect_script_language(text: str) -> Language:
    if any("\u0a80" <= char <= "\u0aff" for char in text):
        return Language.GU
    if any("\u0900" <= char <= "\u097f" for char in text):
        return Language.HI
    return Language.EN


class SarvamTransliterator:
    """Converts Devanagari/Gujarati names to Latin script for cross-verification."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def to_latin(self, text: str) -> str | None:
        source = detect_script_language(text)
        if source is Language.EN:
            return text
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self._settings.sarvam_transliterate_url,
                    headers={"api-subscription-key": self._settings.sarvam_api_key},
                    json={
                        "input": text,
                        "source_language_code": _SARVAM_CODES[source],
                        "target_language_code": "en-IN",
                    },
                )
                response.raise_for_status()
                return str(response.json()["transliterated_text"])
        except (httpx.HTTPError, KeyError, ValueError):
            return None


def get_translator(settings: Settings) -> Translator:
    return SarvamTranslator(settings) if settings.sarvam_api_key else PassthroughTranslator()


def get_transliterator(settings: Settings) -> SarvamTransliterator | None:
    return SarvamTransliterator(settings) if settings.sarvam_api_key else None


def rag_system_prompt(language: Language, strategy: str) -> str:
    output_language = language if strategy == "native" else Language.EN
    return (
        "You help citizens in Gujarat understand government services. Answer only from the "
        "provided context. Do not add anything the context does not say, such as sizes, "
        "fees, time limits or extra documents. If the context does not contain the answer, "
        "reply with exactly NOT_FOUND and nothing else. "
        "The question may be written in Gujarati, Hindi or English. "
        "Use short sentences and everyday words a first-time applicant understands. "
        "List required documents as a numbered list. "
        "Write plain text: no Markdown symbols such as ** or #. "
        f"Write the answer in {_LANGUAGE_NAMES[output_language]}: every sentence and list "
        "item, even when the context is in English. Only official document names may stay in "
        "English, inside brackets after the translated name, e.g. (Ration Card)."
    )


# Shown when no official text matched; the LLM is not called. TODO native review (hi, gu)
NOT_FOUND_MESSAGES: dict[Language, str] = {
    Language.EN: "I could not find this in the official rules I have. Please check with the office.",
    Language.HI: "मुझे यह जानकारी मेरे पास के आधिकारिक नियमों में नहीं मिली। कृपया कार्यालय से पुष्टि करें।",
    Language.GU: "મને આ માહિતી મારી પાસેના સત્તાવાર નિયમોમાં મળી નથી. કૃપા કરીને કચેરીમાં પૂછો.",
}

AnswerFn = Callable[[str, str], Awaitable[dict[str, Any]]]


@dataclass(frozen=True)
class LocalizedAnswer:
    answer: str
    sources: list[str]
    language: Language
    translation_status: TranslationStatus
    provider: str = "unknown"
    fallback_used: bool = False
    found: bool = True
    source_details: tuple[dict[str, str], ...] = field(default_factory=tuple)
    translator: str = "llm_direct"


def _localized(result: dict[str, Any], language: Language, answer: str, status: TranslationStatus,
               *, fallback_used: bool = False, translator: str = "llm_direct") -> LocalizedAnswer:
    found = bool(result.get("found", True))
    return LocalizedAnswer(
        answer=answer if found else NOT_FOUND_MESSAGES[language],
        sources=list(result.get("sources", [])),
        language=language,
        translation_status=status,
        provider=str(result.get("provider", "unknown")),
        fallback_used=bool(result.get("fallback_used", False)) or fallback_used,
        found=found,
        source_details=tuple(result.get("source_details", ())),
        translator=translator,
    )


async def answer_in_language(
    question: str,
    language: Language,
    *,
    translator: Translator,
    answer_fn: AnswerFn,
    strategy: str,
) -> LocalizedAnswer:
    """answer_fn(question, system_prompt) -> {"answer", "sources", "found", "provider", ...}.

    The question is passed as asked (multilingual retrieval). LLMUnavailable from
    answer_fn propagates; the route then tries the saved demo outputs.
    """
    if language is Language.EN or strategy == "native":
        result = await answer_fn(question, rag_system_prompt(language, "native"))
        status: TranslationStatus = "skipped" if language is Language.EN else "success"
        return _localized(result, language, str(result["answer"]), status)

    # strategy == "translate": English answer, then machine translation.
    result = await answer_fn(question, rag_system_prompt(language, "translate"))
    if not result.get("found", True):
        return _localized(result, language, "", "skipped")
    localized = await translator.translate(str(result["answer"]), Language.EN, language)
    if localized.status == "success":
        return _localized(result, language, localized.text, "success", translator=getattr(translator, "name", "sarvam"))
    # Translation failed: LLM-direct fallback (one more LLM call, answer in the target language).
    logger.warning("translation_failed_llm_direct_fallback")
    native = await answer_fn(question, rag_system_prompt(language, "native"))
    return _localized(native, language, str(native["answer"]), "success", fallback_used=True)
