"""Chunking, LocalVectorIndex (fake embedder), PgVectorRetriever (fake session) and
real multilingual retrieval for Gujarati and Hindi questions."""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from app.services.retrieval import LocalVectorIndex, PgVectorRetriever, RetrievalUnavailable
from app.services.retrieval.chunking import chunk_document, load_sources, parse_front_matter

BACKEND = Path(__file__).resolve().parents[1]


class HashEmbedder:
    """Deterministic bag-of-words embedder: same words -> similar vectors."""

    model_name = "test-hash-embedder"

    def __init__(self) -> None:
        self.calls = 0

    def _vector(self, text: str) -> list[float]:
        vector = np.zeros(384, dtype=np.float32)
        for word in text.lower().split():
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 384] += 1.0
        norm = np.linalg.norm(vector)
        return (vector / norm if norm else vector).tolist()

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


def write_kb(root: Path) -> Path:
    kb = root / "data" / "kb"
    kb.mkdir(parents=True)
    (kb / "ration.md").write_text(
        "---\ntitle: Ration card renewal\nsource_url: https://example.gov.in/ration\nlanguage: en\n---\n"
        "# Ration card renewal\n\nBring the old ration card and an address proof.\n",
        encoding="utf-8",
    )
    (kb / "pan.md").write_text("# PAN card\n\nApply online with an identity proof and a photo.\n", encoding="utf-8")
    (kb / "old.md").write_text("---\nstatus: retired\n---\n# Old\n\nDemo fee Rs 50.\n", encoding="utf-8")
    return kb


def make_index(root: Path, embedder: HashEmbedder) -> LocalVectorIndex:
    return LocalVectorIndex(
        source_dirs=[root / "data" / "kb"],
        index_dir=root / "data" / "index",
        embedder=embedder,
    )


def test_front_matter_is_parsed_and_retired_files_are_skipped(tmp_path: Path) -> None:
    write_kb(tmp_path)
    meta, body = parse_front_matter("---\ntitle: X\nsource_url: https://a.gov.in\n---\nBody")
    assert meta == {"title": "X", "source_url": "https://a.gov.in"} and body == "Body"
    documents = load_sources([tmp_path / "data" / "kb"])
    assert sorted(d.source for d in documents) == ["kb/pan.md", "kb/ration.md"]


def test_chunks_carry_title_and_source_url(tmp_path: Path) -> None:
    write_kb(tmp_path)
    ration = next(d for d in load_sources([tmp_path / "data" / "kb"]) if d.source == "kb/ration.md")
    chunks = chunk_document(ration)
    assert chunks and all(c.source_url == "https://example.gov.in/ration" for c in chunks)
    assert all(len(c.content) <= 800 for c in chunks)


def test_local_index_builds_searches_and_reloads_without_reembedding(tmp_path: Path) -> None:
    write_kb(tmp_path)
    embedder = HashEmbedder()
    index = make_index(tmp_path, embedder)
    hits = asyncio.run(index.search(embedder.embed_query("old ration card address proof"), 2))
    assert hits[0].source == "kb/ration.md" and hits[0].source_url == "https://example.gov.in/ration"
    assert hits[0].distance < hits[1].distance
    assert (tmp_path / "data" / "index" / "embeddings.npy").exists()

    reloaded_embedder = HashEmbedder()
    reloaded = make_index(tmp_path, reloaded_embedder)
    reloaded.ensure_ready()
    assert reloaded_embedder.calls == 0  # loaded from disk, hash unchanged
    assert asyncio.run(reloaded.size()) == asyncio.run(index.size())


def test_local_index_rebuilds_when_a_source_changes(tmp_path: Path) -> None:
    kb = write_kb(tmp_path)
    embedder = HashEmbedder()
    index = make_index(tmp_path, embedder)
    index.ensure_ready()
    (kb / "voter.md").write_text("# Voter ID\n\nForm 6 with age proof.\n", encoding="utf-8")
    index.ensure_ready()
    assert embedder.calls == 2
    hits = asyncio.run(index.search(embedder.embed_query("voter form 6 age proof"), 1))
    assert hits[0].source == "kb/voter.md"


def test_empty_knowledge_base_is_retrieval_unavailable(tmp_path: Path) -> None:
    (tmp_path / "data" / "kb").mkdir(parents=True)
    with pytest.raises(RetrievalUnavailable, match="knowledge_base_empty"):
        make_index(tmp_path, HashEmbedder()).ensure_ready()


class FakeResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return self._rows

    def scalar_one(self) -> int:
        return len(self._rows)


class FakeSession:
    def __init__(self, rows: list[Any], error: Exception | None = None) -> None:
        self.rows, self.error, self.statements = rows, error, []

    async def __aenter__(self) -> FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, statement: Any) -> FakeResult:
        self.statements.append(statement)
        if self.error:
            raise self.error
        return FakeResult(self.rows)


def test_pgvector_retriever_maps_rows_and_orders_by_cosine_distance() -> None:
    from types import SimpleNamespace

    session = FakeSession([SimpleNamespace(content="c1", source="kb/a.md", distance=0.2)])
    retriever = PgVectorRetriever(lambda: lambda: session)
    hits = asyncio.run(retriever.search([0.0] * 384, 3))
    assert hits[0].content == "c1" and hits[0].source == "kb/a.md" and hits[0].distance == 0.2
    sql = str(session.statements[0])
    assert "ORDER BY" in sql and "LIMIT" in sql


def test_pgvector_retriever_returns_page_title_and_official_url() -> None:
    from types import SimpleNamespace

    row = SimpleNamespace(
        content="c1", source="kb/ration-card/x.md", distance=0.1, title="New ration card", source_url="https://ahmedabad.gujarat.gov.in/new-ration-card"
    )
    hits = asyncio.run(PgVectorRetriever(lambda: lambda: FakeSession([row])).search([0.0] * 384, 3))
    assert hits[0].title == "New ration card"
    assert hits[0].source_url == "https://ahmedabad.gujarat.gov.in/new-ration-card"


def test_pgvector_retriever_database_error_is_retrieval_unavailable() -> None:
    session = FakeSession([], error=OperationalError("select", {}, Exception("down")))
    with pytest.raises(RetrievalUnavailable):
        asyncio.run(PgVectorRetriever(lambda: lambda: session).search([0.0] * 384, 3))
    assert asyncio.run(PgVectorRetriever(lambda: lambda: session).size()) is None


@pytest.fixture(scope="module")
def real_index(tmp_path_factory: pytest.TempPathFactory) -> LocalVectorIndex:
    """The real multilingual model over the retired demo checklists, kept as test fixtures (model cached in data/models)."""
    from app.services.embeddings import get_embedder

    index = LocalVectorIndex(
        source_dirs=[BACKEND / "tests" / "fixtures" / "checklists"],
        index_dir=tmp_path_factory.mktemp("index"),
        embedder=get_embedder(),
    )
    index.ensure_ready()
    return index


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("રેશન કાર્ડ રિન્યૂ કરવા માટે કયા દસ્તાવેજો જોઈએ?", "ration-card-renewal.md"),  # Gujarati
        ("મતદાર ઓળખપત્ર માટે શું જોઈએ?", "voter-id.md"),  # Gujarati
        ("राशन कार्ड नवीनीकरण के लिए कौन से दस्तावेज़ चाहिए?", "ration-card-renewal.md"),  # Hindi
        ("पैन कार्ड के लिए आवेदन कैसे करें?", "pan-apply.md"),  # Hindi
    ],
)
def test_real_multilingual_retrieval_gu_hi(real_index: LocalVectorIndex, question: str, expected: str) -> None:
    from app.core.config import get_settings
    from app.services.embeddings import get_embedding

    hits = asyncio.run(real_index.search(get_embedding(question), 3))
    assert hits[0].source.endswith(expected)
    assert hits[0].distance <= get_settings().rag_max_distance


def test_real_retrieval_off_topic_question_is_above_threshold(real_index: LocalVectorIndex) -> None:
    from app.core.config import get_settings
    from app.services.embeddings import get_embedding

    hits = asyncio.run(real_index.search(get_embedding("આજે હવામાન કેવું છે?"), 1))  # "How is the weather today?"
    assert hits[0].distance > get_settings().rag_max_distance
