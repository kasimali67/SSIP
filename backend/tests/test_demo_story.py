"""The saved demo answers are looked up by exact question text, so the questions recorded
by scripts/record_demo_cache.py must be the Ask page chips, character for character."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

from app.services.demo_cache import cache_key
from app.services.i18n import Language

ROOT = Path(__file__).resolve().parents[2]


CACHE_DIR = ROOT / "backend" / "data" / "demo_cache"


def load_demo_questions() -> list[tuple[str, str, str]]:
    spec = importlib.util.spec_from_file_location("record_demo_cache", ROOT / "backend" / "scripts" / "record_demo_cache.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(module.DEMO_QUESTIONS)


def chip_text(lang: str, key: str) -> str:
    source = (ROOT / "frontend" / "lib" / "i18n" / f"{lang}.ts").read_text(encoding="utf-8")
    match = re.search(rf'"{re.escape(key)}":\s*"([^"]+)"', source)
    assert match, f"{key} missing in {lang}.ts"
    return match.group(1)


def shown_chips() -> set[tuple[str, str]]:
    """(language, key) of every chip the Ask page shows, read from frontend/lib/askSuggestions.ts."""
    source = (ROOT / "frontend" / "lib" / "askSuggestions.ts").read_text(encoding="utf-8")
    rows = re.findall(r"^\s*(en|hi|gu):\s*\[([^\]]*)\]", source, flags=re.MULTILINE)
    assert {lang for lang, _ in rows} == {"en", "hi", "gu"}
    return {(lang, key) for lang, keys in rows for key in re.findall(r'"([^"]+)"', keys)}


def test_recorded_questions_are_the_ui_chips() -> None:
    questions = load_demo_questions()
    chips = [(lang, key, text) for lang, key, text in questions if key != "refuse"]
    assert {(lang, key) for lang, key, _ in chips} == shown_chips()
    for lang, key, text in chips:
        assert chip_text(lang, key) == text, (lang, key)


def test_hindi_fee_chip_is_hidden() -> None:
    # Its recorded answer used a wrong Hindi word for the Antyodaya category (2026-12-17).
    chips = shown_chips()
    assert ("hi", "ask.suggest.3") not in chips
    assert ("en", "ask.suggest.3") in chips and ("gu", "ask.suggest.3") in chips


def test_story_has_one_question_that_must_be_refused() -> None:
    refused = [q for q in load_demo_questions() if q[1] == "refuse"]
    assert len(refused) == 1


def test_every_story_question_has_exactly_one_saved_answer() -> None:
    expected = {cache_key(text, Language(lang)) for lang, _key, text in load_demo_questions()}
    saved = {path.stem for path in CACHE_DIR.glob("*.json")}
    assert saved == expected


def test_no_saved_answer_uses_the_wrong_antyodaya_word() -> None:
    # "अत्यधिक" means "excessive"; the Antyodaya ration-card category is "अंत्योदय".
    for path in CACHE_DIR.glob("*.json"):
        answer = json.loads(path.read_text(encoding="utf-8"))["answer"]["answer"]
        assert "अत्यधिक" not in answer, path.name
