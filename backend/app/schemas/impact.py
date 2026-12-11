"""GET /api/impact: the latest evaluation results and the system status, for the Impact page.

Every figure comes from a dated file in backend/eval/results/ written by an evaluation
script that actually ran; nothing here is computed or estimated by the API.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class RetrievalScore(BaseModel):
    language: str  # "all", "en", "hi", "gu"
    n: int
    hit_at_1: float | None = None
    hit_at_5: float | None = None
    mrr: float | None = None
    correct_refusal: float | None = None
    latency_ms_median: float | None = None


class AnswerScore(BaseModel):
    language: str
    n_sent: int
    answered: float | None = None
    key_fact_match: float | None = None
    correct_refusal: float | None = None
    latency_ms_median: float | None = None
    latency_ms_p90: float | None = None


class RagEvaluation(BaseModel):
    date: str
    run_at: str
    commit: str
    n_questions: int
    n_answerable: int
    n_unanswerable: int
    n_per_language: dict[str, int]
    index_chunks: int | None = None
    dense: list[RetrievalScore]
    blended: list[RetrievalScore]
    answers: list[AnswerScore] = Field(default_factory=list)
    answer_providers: dict[str, int] = Field(default_factory=dict)


class OcrScore(BaseModel):
    slice: str  # "all", "lang:en", "condition:rotated", ...
    cards: int
    name: float | None = None
    dob: float | None = None
    gender: float | None = None
    id_last4: float | None = None
    all_fields: float | None = None
    wrong_not_flagged: int = 0
    wrong_values: int = 0


class OcrEvaluation(BaseModel):
    date: str
    run_at: str
    commit: str
    n_cards: int
    provider: str
    scores: list[OcrScore]
    tesseract_installed_langs: list[str] = Field(default_factory=list)


class SystemSummary(BaseModel):
    profile: str
    preset: str
    llm: str
    llm_chain: list[str]
    retrieval: str
    ocr: list[str]
    translation: str
    speech: str
    embeddings_model: str
    index_size: int | None = None


class ImpactResponse(BaseModel):
    rag: RagEvaluation | None = None
    ocr: OcrEvaluation | None = None
    system: SystemSummary
