"""PgVectorRetriever (full profile): cosine search in Postgres with the pgvector HNSW index."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.document_chunk import DocumentChunk
from app.services.retrieval.base import RetrievalUnavailable, RetrievedChunk


class PgVectorRetriever:
    name = "pgvector"

    def __init__(self, sessionmaker: Callable[[], async_sessionmaker[AsyncSession]]) -> None:
        self._sessionmaker = sessionmaker

    async def search(self, query_embedding: list[float], k: int) -> list[RetrievedChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        statement = (
            select(
                DocumentChunk.content,
                DocumentChunk.source,
                DocumentChunk.title,
                DocumentChunk.source_url,
                distance.label("distance"),
            )
            .order_by(distance)
            .limit(k)
        )
        try:
            async with self._sessionmaker()() as session:
                rows: Any = (await session.execute(statement)).all()
        except (SQLAlchemyError, OSError) as exc:
            raise RetrievalUnavailable(f"pgvector_error:{type(exc).__name__}") from exc
        return [
            RetrievedChunk(
                row.content,
                row.source,
                float(row.distance),
                title=getattr(row, "title", None) or row.source,
                source_url=getattr(row, "source_url", None) or "",
            )
            for row in rows
        ]

    async def size(self) -> int | None:
        try:
            async with self._sessionmaker()() as session:
                return int((await session.execute(select(func.count()).select_from(DocumentChunk))).scalar_one())
        except (SQLAlchemyError, OSError):
            return None
