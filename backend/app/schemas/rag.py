from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.i18n import Language


class RagQueryRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=2, max_length=1000)
    language: Language = Language.EN
    # Optional: the service page the question was asked on (part of the answer-cache key).
    service_id: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,40}$")


class SourceRef(BaseModel):
    id: str
    title: str
    url: str = ""


class RagQueryResponse(BaseModel):
    answer: str
    sources: list[str]
    language: Language
    translation_status: Literal["success", "skipped", "failed"]
    # Which provider answered: "gemini", "groq", "openai_compatible", "saved_demo",
    # or "none" when no official text matched (the LLM was not called).
    provider: str = "unknown"
    fallback_used: bool = False
    found: bool = True
    source_details: list[SourceRef] = Field(default_factory=list)
    # True when the same question was answered in the last ANSWER_CACHE_SECONDS and reused.
    cached: bool = False
