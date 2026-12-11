"""Metric helpers of backend/eval/run_rag_eval.py (key-fact matching, percentiles, question file)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

BACKEND = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("run_rag_eval", BACKEND / "eval" / "run_rag_eval.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up while the file runs
    spec.loader.exec_module(module)
    return module


evalmod = _load()


def test_numbers_match_whole_numbers_in_any_script() -> None:
    assert evalmod.fact_in("The fee is Rs 20.", ["20"])
    assert evalmod.fact_in("ફી રુ. ૨૦/- છે", ["20"])
    assert evalmod.fact_in("फ़ीस २० रुपये है", ["20"])
    assert not evalmod.fact_in("The amount is 200 per month.", ["20"])
    assert not evalmod.fact_in("A lump sum of Rs 20,000.", ["20"])
    assert evalmod.fact_in("A lump sum of Rs 20,000.", ["20000", "20,000"])
    assert evalmod.fact_in("4.5 cm x 3.5 cm", ["4.5"])
    assert not evalmod.fact_in("14.5 cm", ["4.5"])


def test_words_match_case_insensitively() -> None:
    assert evalmod.fact_in("The service is FREE of cost.", ["free"])
    assert evalmod.fact_in("यह सेवा मुफ्त है।", ["मुफ़्त", "मुफ्त"])
    assert not evalmod.fact_in("Please visit the office.", ["DigiLocker"])


def test_percentile_interpolates() -> None:
    assert evalmod.percentile([], 0.9) is None
    assert evalmod.percentile([10.0], 0.9) == 10.0
    assert evalmod.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0.5) == 3.0
    assert abs(evalmod.percentile([0.0, 10.0], 0.9) - 9.0) < 1e-9


def test_question_file_is_well_formed() -> None:
    items = [json.loads(line) for line in (BACKEND / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(items) >= 100
    assert len({item["id"] for item in items}) == len(items)
    by_lang = {lang: [i for i in items if i["lang"] == lang] for lang in ("en", "hi", "gu")}
    assert all(len(group) >= 30 for group in by_lang.values())
    unanswerable = [i for i in items if not i["answerable"]]
    assert 0.10 <= len(unanswerable) / len(items) <= 0.20
    for item in items:
        assert item["needs_native_review"] is (item["lang"] != "en")
        if item["answerable"]:
            assert item["expected_sources"] and item["key_facts"]
            assert all(source.startswith("kb/") and (BACKEND / "data" / source).is_file() for source in item["expected_sources"])
        else:
            assert not item["expected_sources"]
    assert sum(1 for i in items if i["live"]) <= 20
