"""Retriever factory: demo -> LocalVectorIndex, full -> PgVectorRetriever."""
from __future__ import annotations

import threading

from app.core.config import AppProfile, Settings, get_settings
from app.services.retrieval.base import RetrievalUnavailable, RetrievedChunk, Retriever
from app.services.retrieval.local_index import LocalVectorIndex
from app.services.retrieval.pgvector import PgVectorRetriever

__all__ = [
    "LocalVectorIndex",
    "PgVectorRetriever",
    "RetrievalUnavailable",
    "RetrievedChunk",
    "Retriever",
    "build_local_index",
    "get_retriever",
]

_local_index: LocalVectorIndex | None = None
_lock = threading.Lock()


def build_local_index(settings: Settings) -> LocalVectorIndex:
    from app.services.embeddings import get_embedder

    return LocalVectorIndex(
        source_dirs=[settings.backend_path(settings.kb_dir), settings.backend_path(settings.checklists_dir)],
        index_dir=settings.backend_path(settings.index_dir),
        embedder=get_embedder(),
    )


def get_local_index() -> LocalVectorIndex:
    global _local_index
    with _lock:
        if _local_index is None:
            _local_index = build_local_index(get_settings())
        return _local_index


def get_retriever(settings: Settings | None = None) -> Retriever:
    settings = settings or get_settings()
    if settings.app_profile is AppProfile.FULL:
        from app.db import get_sessionmaker

        return PgVectorRetriever(get_sessionmaker)
    return get_local_index()


def reset_retriever_cache() -> None:
    global _local_index
    with _lock:
        _local_index = None
