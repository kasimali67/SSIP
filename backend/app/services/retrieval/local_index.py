"""LocalVectorIndex (demo profile): numpy cosine search over an on-disk index.

Files in INDEX_DIR (default backend/data/index/):
  embeddings.npy  float32 [n, 384], L2-normalised
  meta.json       {"hash", "model", "built_at", "chunks": [...]}
The index is rebuilt when the hash of the source files (+ model + chunker version)
changes, so editing a markdown file and restarting is enough.
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from app.services.retrieval.base import RetrievalUnavailable, RetrievedChunk
from app.services.retrieval.chunking import Chunk, chunk_all, load_sources, sources_hash

logger = logging.getLogger(__name__)


class PassageEmbedder(Protocol):
    model_name: str

    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...


class LocalVectorIndex:
    name = "local_index"

    def __init__(self, *, source_dirs: list[Path], index_dir: Path, embedder: PassageEmbedder) -> None:
        self._source_dirs = source_dirs
        self._index_dir = index_dir
        self._embedder = embedder
        self._vectors: np.ndarray | None = None
        self._chunks: list[dict[str, Any]] = []
        self._hash = ""
        self._lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._embedder.model_name

    def _paths(self) -> tuple[Path, Path]:
        return self._index_dir / "embeddings.npy", self._index_dir / "meta.json"

    def _load_from_disk(self, expected_hash: str) -> bool:
        vectors_path, meta_path = self._paths()
        if not (vectors_path.exists() and meta_path.exists()):
            return False
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("hash") != expected_hash:
                return False
            vectors = np.load(vectors_path)
        except (OSError, ValueError) as exc:
            logger.warning("local_index_unreadable", extra={"reason": type(exc).__name__})
            return False
        if vectors.shape[0] != len(meta["chunks"]):
            return False
        self._vectors, self._chunks, self._hash = vectors.astype(np.float32), list(meta["chunks"]), expected_hash
        return True

    def _build(self, chunks: list[Chunk], digest: str) -> None:
        texts = [chunk.content for chunk in chunks]
        vectors = np.asarray(self._embedder.embed_passages(texts), dtype=np.float32).reshape(len(texts), -1)
        self._index_dir.mkdir(parents=True, exist_ok=True)
        vectors_path, meta_path = self._paths()
        np.save(vectors_path, vectors)
        meta = {
            "hash": digest,
            "model": self._embedder.model_name,
            "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "chunks": [asdict(chunk) for chunk in chunks],
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        self._vectors, self._chunks, self._hash = vectors, meta["chunks"], digest
        logger.info("local_index_built", extra={"chunks": len(chunks)})

    def ensure_ready(self) -> None:
        """Load the index from disk, or rebuild it when the sources changed. Thread-safe."""
        with self._lock:
            documents = load_sources(self._source_dirs)
            digest = sources_hash(documents, self._embedder.model_name)
            if self._vectors is not None and self._hash == digest:
                return
            if self._load_from_disk(digest):
                return
            chunks = chunk_all(documents)
            if not chunks:
                raise RetrievalUnavailable("knowledge_base_empty")
            try:
                self._build(chunks, digest)
            except RetrievalUnavailable:
                raise
            except Exception as exc:  # noqa: BLE001 - embedding model missing, disk errors
                raise RetrievalUnavailable(f"index_build_failed:{type(exc).__name__}") from exc

    def _search_sync(self, query_embedding: list[float], k: int) -> list[RetrievedChunk]:
        self.ensure_ready()
        assert self._vectors is not None
        query = np.asarray(query_embedding, dtype=np.float32)
        norm = float(np.linalg.norm(query))
        if norm == 0.0:
            return []
        similarities = self._vectors @ (query / norm)
        top = np.argsort(-similarities)[:k]
        results: list[RetrievedChunk] = []
        for position in top:
            chunk = self._chunks[int(position)]
            results.append(
                RetrievedChunk(
                    content=chunk["content"],
                    source=chunk["source"],
                    distance=round(1.0 - float(similarities[int(position)]), 4),
                    title=chunk.get("title", ""),
                    source_url=chunk.get("source_url", ""),
                )
            )
        return results

    async def search(self, query_embedding: list[float], k: int) -> list[RetrievedChunk]:
        return await asyncio.to_thread(self._search_sync, query_embedding, k)

    async def size(self) -> int | None:
        return len(self._chunks) if self._vectors is not None else None

    def stats(self) -> dict[str, Any]:
        return {"chunks": len(self._chunks) if self._vectors is not None else None, "hash": self._hash[:12] or None}
