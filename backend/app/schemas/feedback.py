"""Answer feedback ("Was this useful?"). Carries no personal data: no question text,
no answer text, no user id, no IP address."""
from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.services.i18n import Language

SourceId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ProviderName = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z_]{1,40}$")]


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    helpful: bool
    language: Language
    provider: ProviderName = "unknown"
    found: bool = True
    # Source document ids of the answer (file paths in the knowledge base), not user data.
    source_ids: list[SourceId] = Field(default_factory=list, max_length=8)


class FeedbackResponse(BaseModel):
    ok: bool = True


class FeedbackSummary(BaseModel):
    total: int
    helpful: int
    not_helpful: int
    by_language: dict[str, dict[str, int]]
