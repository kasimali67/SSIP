"""Impact page data: the newest dated evaluation results plus the system status.

Reads backend/eval/results/<YYYY-MM-DD>.json (RAG, from eval/run_rag_eval.py) and
<YYYY-MM-DD>-ocr.json (OCR, from eval/run_ocr_eval.py). Files with any other name (for
example the kept "before the deskew fix" run) are ignored. A missing or unreadable file
gives `None`, never a made-up figure.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.impact import (
    AnswerScore,
    ImpactResponse,
    OcrEvaluation,
    OcrScore,
    RagEvaluation,
    RetrievalScore,
    SystemSummary,
)
from app.services.system_status import system_status

logger = logging.getLogger(__name__)

RESULTS_DIR = Path(__file__).resolve().parents[2] / "eval" / "results"
_RAG_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")
_OCR_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}-ocr\.json$")


def _latest(directory: Path, pattern: re.Pattern[str]) -> Path | None:
    if not directory.is_dir():
        return None
    names = sorted(path.name for path in directory.iterdir() if pattern.match(path.name))
    return directory / names[-1] if names else None


def _read(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("impact_results_unreadable", extra={"file": path.name})
        return None
    return data if isinstance(data, dict) else None


def rag_evaluation(directory: Path = RESULTS_DIR) -> RagEvaluation | None:
    data = _read(_latest(directory, _RAG_FILE))
    if data is None:
        return None
    try:
        meta = data["meta"]
        live = data.get("live") or {}
        return RagEvaluation(
            date=meta["date"],
            run_at=meta["run_at"],
            commit=meta.get("commit", "unknown"),
            n_questions=meta["n_questions"],
            n_answerable=meta["n_answerable"],
            n_unanswerable=meta["n_unanswerable"],
            n_per_language=meta.get("n_per_language", {}),
            index_chunks=meta.get("index_chunks"),
            dense=[RetrievalScore(language=lang, **_pick(s, RetrievalScore)) for lang, s in data["retrieval"]["dense"].items()],
            blended=[RetrievalScore(language=lang, **_pick(s, RetrievalScore)) for lang, s in data["retrieval"]["blended"].items()],
            answers=[AnswerScore(language=lang, **_pick(s, AnswerScore)) for lang, s in live.get("by_language", {}).items()],
            answer_providers=(live.get("by_language", {}).get("all", {}) or {}).get("providers", {}),
        )
    except (KeyError, TypeError, ValidationError):
        logger.warning("impact_rag_results_bad_shape")
        return None


def ocr_evaluation(directory: Path = RESULTS_DIR) -> OcrEvaluation | None:
    data = _read(_latest(directory, _OCR_FILE))
    if data is None:
        return None
    try:
        meta = data["meta"]
        # The first provider run with results: the configured Tesseract run (no API calls).
        provider, run = next((name, run) for name, run in data["runs"].items() if isinstance(run, dict) and "summary" in run)
        return OcrEvaluation(
            date=meta["date"],
            run_at=meta["run_at"],
            commit=meta.get("commit", "unknown"),
            n_cards=meta["n_cards"],
            provider=provider,
            scores=[OcrScore(slice=name, **_pick(s, OcrScore)) for name, s in run["summary"].items()],
            tesseract_installed_langs=meta.get("tesseract_installed_langs", []),
        )
    except (KeyError, TypeError, StopIteration, ValidationError):
        logger.warning("impact_ocr_results_bad_shape")
        return None


def _pick(source: dict[str, Any], model: type) -> dict[str, Any]:
    fields = set(model.model_fields) - {"language", "slice"}
    return {key: value for key, value in source.items() if key in fields}


async def impact(settings: Settings, directory: Path = RESULTS_DIR) -> ImpactResponse:
    status = await system_status(settings)
    providers = status["providers"]
    return ImpactResponse(
        rag=rag_evaluation(directory),
        ocr=ocr_evaluation(directory),
        system=SystemSummary(
            profile=status["profile"],
            preset=status["preset"],
            llm=providers["llm"],
            llm_chain=providers["llm_chain"],
            retrieval=providers["retrieval"],
            ocr=providers["ocr"],
            translation=providers["translation"],
            speech=providers["speech"],
            embeddings_model=status["embeddings_model"],
            index_size=status["index_size"],
        ),
    )
