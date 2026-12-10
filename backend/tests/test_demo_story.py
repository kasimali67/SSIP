"""The saved demo answers are looked up by exact question text, so the questions recorded
by scripts/record_demo_cache.py must be the Ask page chips, character for character."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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


def test_recorded_questions_are_the_ui_chips() -> None:
    questions = load_demo_questions()
    chips = [(lang, key, text) for lang, key, text in questions if key != "refuse"]
    assert {(lang, key) for lang, key, _ in chips} == {
        (lang, f"ask.suggest.{n}") for lang in ("en", "hi", "gu") for n in (1, 2, 3)
    }
    for lang, key, text in chips:
        assert chip_text(lang, key) == text, (lang, key)


def test_story_has_one_question_that_must_be_refused() -> None:
    refused = [q for q in load_demo_questions() if q[1] == "refuse"]
    assert len(refused) == 1
