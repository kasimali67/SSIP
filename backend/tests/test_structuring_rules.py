"""Rule-based structuring (used when no AI provider is available, e.g. the offline demo)."""
from __future__ import annotations

import asyncio

from app.services.ocr.providers import OcrLine, OcrText
from app.services.structuring import structure_document

# Tesseract output for docs/demo/specimen-card.png on a machine without Gujarati language
# data (recorded 2026-12-10): the Gujarati lines become low-confidence noise.
SPECIMEN_TESSERACT = [
    OcrLine("Aye Bi $1$", 0.35),
    OcrLine("SAMPLE IDENTITY CARD (DEMO) ( seecimen ]", 0.77),
    OcrLine("AY SH UE", 0.35),
    OcrLine("Specimen Kumar Patel", 0.96),
    OcrLine("BH cslUl / DOB: 15/08/1990", 0.60),
    OcrLine("yeu / Male", 0.44),
    OcrLine("0000 0000 4321", 0.95),
]


def test_rules_pick_the_clearest_name_line_not_the_first() -> None:
    document = asyncio.run(structure_document(OcrText(lines=SPECIMEN_TESSERACT, provider="tesseract"), use_llm=False))
    assert document.name.value == "Specimen Kumar Patel"
    assert document.dob.value == "1990-08-15"
    assert document.gender.value == "M"
    assert document.id_masked.value == "XXXX-XXXX-4321"
    assert document.extraction_method == "rules"
