"""Blended retrieval: service-name keywords re-rank dense candidates (app/services/retrieval/blend.py)."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.services.retrieval.base import RetrievedChunk
from app.services.retrieval.blend import KEYWORD_BONUS, blend, service_of, services_named
from app.services.retrieval.chunking import chunk_document, load_sources
from app.services.retrieval.local_index import LocalVectorIndex

BACKEND = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What is the fee for a domicile certificate?", {"domicile-certificate"}),
        ("नॉन क्रीमी लेयर प्रमाणपत्र के लिए कौन से दस्तावेज़ चाहिए?", {"non-creamy-layer"}),
        ("આધારમાં સરનામું કેવી રીતે બદલવું?", {"aadhaar-update"}),
        ("पैन कार्ड के लिए आवेदन कैसे करें?", {"pan-apply"}),
        ("How do I apply in Japan?", set()),  # "pan" only as a whole word
        ("What is the capital of France?", set()),
    ],
)
def test_services_named(question: str, expected: set[str]) -> None:
    assert services_named(question) == expected


def test_service_of_reads_the_kb_folder() -> None:
    assert service_of("kb/pension/ahmedabad.gujarat.gov.in--social-security.md") == "pension"
    assert service_of("checklists/ration-card.md") == ""


def test_blend_moves_the_named_service_up_and_keeps_others() -> None:
    candidates = [
        RetrievedChunk("voter", "kb/voter-id/a.md", 0.40),
        RetrievedChunk("aadhaar", "kb/aadhaar-update/b.md", 0.50),
        RetrievedChunk("other", "kb/pension/c.md", 0.60),
    ]
    ranked = blend("આધારમાં સરનામું કેવી રીતે બદલવું?", candidates, 2)
    assert [chunk.source for chunk in ranked] == ["kb/aadhaar-update/b.md", "kb/voter-id/a.md"]
    assert ranked[0].distance == pytest.approx(0.50 - KEYWORD_BONUS)
    assert ranked[1].distance == pytest.approx(0.40)  # unrelated chunks keep their distance


def test_blend_without_a_service_name_is_dense_order() -> None:
    candidates = [RetrievedChunk("x", "kb/voter-id/a.md", 0.3), RetrievedChunk("y", "kb/pension/b.md", 0.2)]
    assert blend("hello", candidates, 1) == candidates[:1]


def test_blend_accepts_plain_tuples_from_older_retrievers() -> None:
    candidates = [("x", "checklists/a.md", 0.3), ("y", "checklists/b.md", 0.2)]
    assert blend("ration card", candidates, 2) == sorted(candidates, key=lambda c: c[2])


def test_kb_chunks_carry_the_trilingual_service_label() -> None:
    documents = [d for d in load_sources([BACKEND / "data" / "kb"]) if d.source.startswith("kb/domicile-certificate/")]
    assert documents, "the knowledge base should contain the domicile page"
    chunks = chunk_document(documents[0])
    assert chunks and all("Domicile certificate" in c.content and "ડોમીસાઈલ" in c.content for c in chunks)


@pytest.fixture(scope="module")
def kb_index(tmp_path_factory: pytest.TempPathFactory) -> LocalVectorIndex:
    """The real multilingual model over the real knowledge base in data/kb."""
    from app.services.embeddings import get_embedder

    index = LocalVectorIndex(
        source_dirs=[BACKEND / "data" / "kb"],
        index_dir=tmp_path_factory.mktemp("kb-index"),
        embedder=get_embedder(),
    )
    index.ensure_ready()
    return index


@pytest.mark.parametrize(
    ("question", "service"),
    [
        ("નવું રેશન કાર્ડ મેળવવા માટે કયા પુરાવા જોઈએ?", "ration-card"),  # Gujarati
        ("नया राशन कार्ड बनवाने के लिए कौन से दस्तावेज़ चाहिए?", "ration-card"),  # Hindi
        ("पैन कार्ड के लिए आवेदन कैसे करें?", "pan-apply"),  # Hindi, dense-only ranks ration card first
        ("આધારમાં સરનામું કેવી રીતે બદલવું?", "aadhaar-update"),  # Gujarati, dense-only ranks voter ID first
        ("What is the fee for a domicile certificate?", "domicile-certificate"),  # English vs a Gujarati page
        ("Who is eligible for the old age pension?", "pension"),
    ],
)
def test_real_blended_retrieval_over_the_knowledge_base(kb_index: LocalVectorIndex, question: str, service: str) -> None:
    from app.core.config import get_settings
    from app.services.embeddings import get_embedding
    from app.services.retrieval.blend import CANDIDATE_POOL

    pool = asyncio.run(kb_index.search(get_embedding(question), CANDIDATE_POOL))
    top = blend(question, pool, 3)
    assert service_of(top[0].source) == service
    assert top[0].distance <= get_settings().rag_max_distance


def test_real_off_topic_question_stays_out_of_the_knowledge_base(kb_index: LocalVectorIndex) -> None:
    from app.core.config import get_settings
    from app.services.embeddings import get_embedding

    question = "What is the capital of France?"
    top = blend(question, asyncio.run(kb_index.search(get_embedding(question), 25)), 3)
    assert top[0].distance > get_settings().rag_max_distance
