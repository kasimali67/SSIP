"""Gemini vision OCR provider (fake chain) and grounding of its prefilled fields."""
from __future__ import annotations

import asyncio
from typing import Any

import pytest

from app.services.llm import LLMResult, LLMUnavailable
from app.services.ocr.providers import (
    GEMINI_CLEAR_LINE_CONFIDENCE,
    GEMINI_UNCLEAR_LINE_CONFIDENCE,
    GeminiVisionProvider,
    OcrUnavailable,
)
from app.services.structuring import structure_document

SPECIMEN = {
    "lines": [
        {"text": "SPECIMEN - NOT A REAL DOCUMENT", "clear": True},
        {"text": "Asha Demo Patel", "clear": True},
        {"text": "DOB: 01/01/1990", "clear": False},
        {"text": "Female", "clear": True},
        {"text": "0000 1111 2222", "clear": True},
    ],
    "name": {"value": "Asha Demo Patel", "line": 1},
    "dob": {"value": "1990-01-01", "line": 2},
    "gender": {"value": "F", "line": 3},
}


class FakeChain:
    def __init__(self, data: dict[str, Any] | None = None, error: bool = False) -> None:
        self.data, self.error, self.calls = data or {}, error, 0

    @property
    def active_provider(self) -> str:
        return "gemini"

    async def generate_json(self, **kwargs: Any) -> tuple[dict[str, Any], LLMResult]:
        self.calls += 1
        assert kwargs["image"].mime_type == "image/png"
        if self.error:
            raise LLMUnavailable("down")
        return self.data, LLMResult(text="{}", provider="gemini")


def test_gemini_vision_returns_lines_with_fixed_priors_and_prefilled_fields() -> None:
    ocr = asyncio.run(GeminiVisionProvider(FakeChain(SPECIMEN)).extract(b"png"))
    assert ocr.provider == "gemini_vision" and not ocr.is_demo
    assert [line.confidence for line in ocr.lines] == [
        GEMINI_CLEAR_LINE_CONFIDENCE,
        GEMINI_CLEAR_LINE_CONFIDENCE,
        GEMINI_UNCLEAR_LINE_CONFIDENCE,
        GEMINI_CLEAR_LINE_CONFIDENCE,
        GEMINI_CLEAR_LINE_CONFIDENCE,
    ]
    assert ocr.prefilled is not None and ocr.prefilled["name"]["value"] == "Asha Demo Patel"


def test_prefilled_fields_are_grounded_and_id_is_masked_without_another_llm_call(monkeypatch: pytest.MonkeyPatch) -> None:
    async def no_llm(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("structuring must not call the LLM again")

    monkeypatch.setattr("app.services.structuring.chat_json", no_llm)
    ocr = asyncio.run(GeminiVisionProvider(FakeChain(SPECIMEN)).extract(b"png"))
    document = asyncio.run(structure_document(ocr))
    assert document.extraction_method == "llm"
    assert document.name.value == "Asha Demo Patel" and document.name.confidence == GEMINI_CLEAR_LINE_CONFIDENCE
    assert document.dob.needs_review  # read from an unclear line
    assert document.id_masked.value == "XXXX-XXXX-2222" and document.id_last4 == "2222"


def test_hallucinated_prefilled_value_gets_zero_confidence() -> None:
    data = dict(SPECIMEN, name={"value": "Somebody Else", "line": 1})
    ocr = asyncio.run(GeminiVisionProvider(FakeChain(data)).extract(b"png"))
    document = asyncio.run(structure_document(ocr))
    assert document.name.value == "Somebody Else" and document.name.confidence == 0.0


def test_gemini_vision_failure_is_ocr_unavailable_so_the_chain_moves_on() -> None:
    with pytest.raises(OcrUnavailable):
        asyncio.run(GeminiVisionProvider(FakeChain(error=True)).extract(b"png"))
    with pytest.raises(OcrUnavailable):
        asyncio.run(GeminiVisionProvider(FakeChain({"lines": "not a list"})).extract(b"png"))
