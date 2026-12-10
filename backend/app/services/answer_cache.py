"""Short-lived answer cache: the same (question, language, service) within ANSWER_CACHE_SECONDS
(default 600 s) gets the answer again without a new AI call.

- In memory only (one process); lost on restart; at most ANSWER_CACHE_MAX_ENTRIES answers,
  the oldest dropped first.
- The key is a hash of the normalised question (same normalisation as the saved demo
  answers), language and optional service id; the question text itself is not kept.
- Only live answers are cached. Saved demo replays are not (they are already local), so a
  replay is never presented as a fresh answer.
- A cached answer keeps its original provider and is marked `cached: true`.
"""
from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

from app.core.config import Settings
from app.services.demo_cache import SAVED_PROVIDER, normalise_question
from app.services.i18n import Language, LocalizedAnswer


@dataclass(frozen=True)
class _Entry:
    answer: LocalizedAnswer
    stored_at: float


class AnswerCache:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: OrderedDict[str, _Entry] = OrderedDict()

    @staticmethod
    def key(question: str, language: Language, service_id: str | None) -> str:
        raw = f"{language.value}|{service_id or ''}|{normalise_question(question)}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, settings: Settings, question: str, language: Language, service_id: str | None) -> LocalizedAnswer | None:
        if settings.answer_cache_seconds <= 0:
            return None
        key = self.key(question, language, service_id)
        entry = self._entries.get(key)
        if entry is None:
            return None
        if self._clock() - entry.stored_at > settings.answer_cache_seconds:
            del self._entries[key]
            return None
        return entry.answer

    def put(self, settings: Settings, question: str, service_id: str | None, answer: LocalizedAnswer) -> None:
        if settings.answer_cache_seconds <= 0 or answer.provider == SAVED_PROVIDER:
            return
        key = self.key(question, answer.language, service_id)
        self._entries[key] = _Entry(answer, self._clock())
        self._entries.move_to_end(key)
        while len(self._entries) > max(settings.answer_cache_max_entries, 1):
            self._entries.popitem(last=False)

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)


_cache = AnswerCache()


def get_answer_cache() -> AnswerCache:
    return _cache
