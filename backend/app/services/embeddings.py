"""Multilingual sentence embeddings (fastembed, ONNX, CPU).

Model: EMBEDDINGS_MODEL, default sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
(384-d, ~50 languages incl. Hindi and Gujarati; the only multilingual 384-d model in
fastembed 0.8.0). 384 dimensions keep the pgvector column unchanged. This model needs
no "query:"/"passage:" prefixes. Vectors are L2-normalised, so cosine = dot product.

The model is loaded on first use (not at import), once per process.
"""
from __future__ import annotations

import threading
from typing import Any, Protocol

import numpy as np

from app.core.config import get_settings
from app.models.document_chunk import EMBEDDING_DIMENSIONS


class EmbeddingsUnavailable(RuntimeError):
    """The embedding model could not be loaded (e.g. first run without internet)."""


class Embedder(Protocol):
    model_name: str

    def embed_query(self, text: str) -> list[float]: ...

    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


class FastEmbedEmbedder:
    def __init__(self, model_name: str, cache_dir: str | None = None) -> None:
        self.model_name = model_name
        self._cache_dir = cache_dir
        self._model: Any | None = None
        self._lock = threading.Lock()

    def _get_model(self) -> Any:
        with self._lock:
            if self._model is None:
                from fastembed import TextEmbedding

                try:
                    self._model = TextEmbedding(model_name=self.model_name, cache_dir=self._cache_dir)
                except Exception as exc:  # noqa: BLE001 - download/ONNX errors
                    raise EmbeddingsUnavailable(type(exc).__name__) from exc
            return self._model

    def _embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, EMBEDDING_DIMENSIONS), dtype=np.float32)
        vectors = np.asarray(list(self._get_model().embed(texts)), dtype=np.float32)
        if vectors.shape[1] != EMBEDDING_DIMENSIONS:
            raise RuntimeError(
                f"Embedding model returned {vectors.shape[1]} dimensions, expected {EMBEDDING_DIMENSIONS}"
            )
        return _normalise(vectors)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0].tolist()

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts).tolist()

    def embed_passages_array(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts)


_embedders: dict[str, FastEmbedEmbedder] = {}
_embedders_lock = threading.Lock()


def get_embedder() -> FastEmbedEmbedder:
    settings = get_settings()
    name = settings.embeddings_model
    with _embedders_lock:
        if name not in _embedders:
            cache_dir = settings.backend_path(settings.embeddings_cache_dir)
            cache_dir.mkdir(parents=True, exist_ok=True)
            _embedders[name] = FastEmbedEmbedder(name, str(cache_dir))
        return _embedders[name]


def get_embedding(text: str) -> list[float]:
    return get_embedder().embed_query(text)


def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    return get_embedder().embed_passages(texts)
