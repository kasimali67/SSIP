from __future__ import annotations

from typing import NamedTuple, Protocol


class RetrievalUnavailable(RuntimeError):
    """The retriever cannot answer (index missing and cannot be built, database down, ...)."""


class RetrievedChunk(NamedTuple):
    """Indexable like the old (content, source, distance) tuples."""

    content: str
    source: str
    distance: float  # cosine distance, 0 = identical
    title: str = ""
    source_url: str = ""


class Retriever(Protocol):
    name: str

    async def search(self, query_embedding: list[float], k: int) -> list[RetrievedChunk]: ...

    async def size(self) -> int | None: ...
