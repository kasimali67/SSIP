"""Pluggable OCR providers with an ordered fallback chain.

Profile defaults (Settings.effective_ocr_chain; OCR_PROVIDER_CHAIN overrides):
  demo: gemini_vision -> tesseract -> demo_fixture
  full: google_vision -> gemini_vision -> tesseract -> demo_fixture
(demo_fixture is never in the chain when APP_ENV=production.)

Every provider receives already-preprocessed PNG bytes (from the existing
OpenCV step) and returns lines with 0.00-1.00 confidence. Nothing touches
disk and no recognised text is ever logged.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Protocol

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float  # 0.00 - 1.00


@dataclass(frozen=True)
class OcrText:
    lines: list[OcrLine] = field(default_factory=list)
    provider: str = ""
    is_demo: bool = False
    # Providers that already structure the document (Gemini vision) put
    # {"name"|"dob"|"gender": {"value": str|None, "line": int|None}} here; the
    # structuring step then grounds them against `lines` instead of calling the LLM again.
    prefilled: dict[str, dict[str, Any]] | None = None


class OcrUnavailable(RuntimeError):
    """Raised when no configured provider could read the document."""


class OcrProvider(Protocol):
    name: str

    async def extract(self, image_png: bytes) -> OcrText: ...


class GoogleVisionProvider:
    name = "google_vision"

    def __init__(self) -> None:
        from google.cloud import vision  # lazy: missing creds must not break imports

        self._vision = vision
        self._client = vision.ImageAnnotatorClient()  # raises if credentials are missing

    async def extract(self, image_png: bytes) -> OcrText:
        return await asyncio.to_thread(self._extract_sync, image_png)

    def _extract_sync(self, image_png: bytes) -> OcrText:
        vision = self._vision
        response = self._client.document_text_detection(
            image=vision.Image(content=image_png),
            image_context=vision.ImageContext(language_hints=["en", "hi", "gu"]),
        )
        if response.error.message:
            raise OcrUnavailable("vision_api_error")
        lines: list[OcrLine] = []
        for page in response.full_text_annotation.pages:
            for block in page.blocks:
                for paragraph in block.paragraphs:
                    words = ["".join(symbol.text for symbol in word.symbols) for word in paragraph.words]
                    text = " ".join(words).strip()
                    if text:
                        lines.append(OcrLine(text=text, confidence=round(float(paragraph.confidence), 2)))
        return OcrText(lines=lines, provider=self.name)


class TesseractProvider:
    """Offline fallback. Needs the tesseract binary plus hin/guj traineddata."""

    name = "tesseract"

    def __init__(self) -> None:
        import pytesseract

        settings = get_settings()
        if settings.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        pytesseract.get_tesseract_version()  # raises if the binary is missing
        self._pytesseract = pytesseract
        self._langs = settings.tesseract_langs

    async def extract(self, image_png: bytes) -> OcrText:
        return await asyncio.to_thread(self._extract_sync, image_png)

    def _extract_sync(self, image_png: bytes) -> OcrText:
        import cv2
        import numpy as np

        image = cv2.imdecode(np.frombuffer(image_png, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise OcrUnavailable("undecodable_image")
        data = self._pytesseract.image_to_data(
            image, lang=self._langs, output_type=self._pytesseract.Output.DICT
        )
        grouped: dict[tuple[int, int, int], list[tuple[str, float]]] = {}
        for index, word in enumerate(data["text"]):
            confidence = float(data["conf"][index])
            if not str(word).strip() or confidence < 0:
                continue
            key = (data["block_num"][index], data["par_num"][index], data["line_num"][index])
            grouped.setdefault(key, []).append((str(word), confidence / 100.0))
        del image
        lines = [
            OcrLine(
                text=" ".join(word for word, _ in words),
                confidence=round(sum(conf for _, conf in words) / len(words), 2),
            )
            for _, words in sorted(grouped.items())
        ]
        return OcrText(lines=lines, provider=self.name)


_GEMINI_OCR_PROMPT = (
    "You read photos of Indian identity documents and certificates (English, Hindi, Gujarati). "
    "Return ONLY a JSON object: "
    '{"lines": [{"text": string, "clear": boolean}], '
    '"name": {"value": string or null, "line": integer or null}, '
    '"dob": {"value": string or null, "line": integer or null}, '
    '"gender": {"value": string or null, "line": integer or null}}. '
    "lines: every printed text line, top to bottom, exactly as printed in its own script; "
    "clear=false when the line is blurred, cut off or partly guessed. "
    "line: the 0-based index in lines the value was read from. "
    "name: the document holder's full name in Latin script if printed, copied exactly with every "
    "word of its line, even a word such as Specimen (not a father's/husband's name, not the authority). "
    "dob: YYYY-MM-DD, or YYYY if only the year is printed. gender: M, F or T. "
    "Use null when a field is not printed. Never guess or invent text."
)
# Gemini gives no per-line confidence. These are fixed priors, not calibrated scores:
# a clear line counts as readable, an unclear line falls below the review threshold (0.75).
GEMINI_CLEAR_LINE_CONFIDENCE = 0.9
GEMINI_UNCLEAR_LINE_CONFIDENCE = 0.6


class GeminiVisionProvider:
    """Gemini vision: transcribes the lines and structures name/dob/gender in one call.

    The full ID number is in the image (as with any cloud OCR) and in the returned lines;
    it is masked locally to the last 4 digits by the structuring step and never logged.
    """

    name = "gemini_vision"

    def __init__(self, chain: Any | None = None) -> None:
        from app.services.llm import build_vision_chain

        self._chain = chain or build_vision_chain(get_settings())
        if self._chain.active_provider == "none":
            raise OcrUnavailable("gemini_not_configured")  # skipped by _build_chain

    async def extract(self, image_png: bytes) -> OcrText:
        from app.services.llm import ImageInput, LLMUnavailable

        try:
            data, _ = await self._chain.generate_json(
                system=_GEMINI_OCR_PROMPT,
                user="Read this document and return the JSON object.",
                image=ImageInput(data=image_png, mime_type="image/png"),
            )
        except LLMUnavailable as exc:
            raise OcrUnavailable("gemini_vision_failed") from exc
        raw_lines = data.get("lines")
        if not isinstance(raw_lines, list):
            raise OcrUnavailable("gemini_vision_bad_json")
        lines: list[OcrLine] = []
        for item in raw_lines:
            if isinstance(item, dict) and str(item.get("text", "")).strip():
                clear = item.get("clear", True) is not False
                lines.append(
                    OcrLine(
                        text=str(item["text"]).strip(),
                        confidence=GEMINI_CLEAR_LINE_CONFIDENCE if clear else GEMINI_UNCLEAR_LINE_CONFIDENCE,
                    )
                )
        prefilled = {key: data[key] for key in ("name", "dob", "gender") if isinstance(data.get(key), dict)}
        return OcrText(lines=lines, provider=self.name, prefilled=prefilled or None)


# Synthetic SPECIMEN sample only (same person as the SPECIMEN card in docs/demo/ and the
# sandbox records). The ID uses leading 0s, which real Aadhaar numbers never have.
_DEMO_LINES = [
    OcrLine("SPECIMEN - SAMPLE IDENTITY CARD (DEMO)", 0.97),
    OcrLine("Specimen Kumar Patel", 0.93),
    OcrLine("DOB: 15/08/1990", 0.71),
    OcrLine("Male", 0.95),
    OcrLine("0000 0000 4321", 0.96),
]


class DemoFixtureProvider:
    """Last-resort provider for offline pitches. Always flagged is_demo=True."""

    name = "demo_fixture"

    async def extract(self, image_png: bytes) -> OcrText:
        return OcrText(lines=list(_DEMO_LINES), provider=self.name, is_demo=True)


_REGISTRY: dict[str, type] = {
    GoogleVisionProvider.name: GoogleVisionProvider,
    GeminiVisionProvider.name: GeminiVisionProvider,
    TesseractProvider.name: TesseractProvider,
    DemoFixtureProvider.name: DemoFixtureProvider,
}


@lru_cache
def _build_chain(names: tuple[str, ...]) -> tuple[OcrProvider, ...]:
    """Built once per process. Restart the server after fixing credentials."""
    providers: list[OcrProvider] = []
    for name in names:
        provider_cls = _REGISTRY.get(name)
        if provider_cls is None:
            logger.warning("ocr_provider_unknown", extra={"provider": name})
            continue
        try:
            providers.append(provider_cls())
        except Exception as exc:  # noqa: BLE001 - any init failure means "skip this provider"
            logger.warning("ocr_provider_unavailable", extra={"provider": name, "reason": type(exc).__name__})
    return tuple(providers)


def active_ocr_providers() -> list[str]:
    """Providers of the configured chain that could actually start (for /health)."""
    return [provider.name for provider in _build_chain(tuple(get_settings().effective_ocr_chain))]


async def run_ocr(image_png: bytes) -> OcrText:
    settings = get_settings()
    for provider in _build_chain(tuple(settings.effective_ocr_chain)):
        try:
            result = await asyncio.wait_for(provider.extract(image_png), timeout=settings.ocr_timeout_seconds)
        except Exception as exc:  # noqa: BLE001 - fall through to the next provider
            reason = type(exc).__name__  # type only: exception text may contain request URLs
            logger.warning("ocr_provider_failed provider=%s reason=%s", provider.name, reason,
                           extra={"provider": provider.name, "reason": reason})
            continue
        if result.lines:
            return result
    raise OcrUnavailable("all_ocr_providers_failed")
