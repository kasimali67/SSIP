"""Show which knowledge-base chunks the local index returns for some questions.

Prints, per question, the top hits with cosine distance and whether they pass the
answer thresholds (RAG_MAX_DISTANCE and RAG_RELATIVE_MARGIN). No LLM is called.
Run from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/kb_probe.py                # built-in questions
    backend/.venv/Scripts/python -I backend/scripts/kb_probe.py "question" ... # your own
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.services.embeddings import get_embedding  # noqa: E402
from app.services.rag_engine import select_relevant  # noqa: E402
from app.services.retrieval import get_local_index  # noqa: E402
from app.services.retrieval.blend import CANDIDATE_POOL, blend  # noqa: E402

BLENDED = True

# (question, service the right page belongs to)
DEFAULT_QUESTIONS: tuple[tuple[str, str], ...] = (
    ("What documents do I need for a new ration card?", "ration-card"),
    ("નવું રેશન કાર્ડ મેળવવા માટે કયા પુરાવા જોઈએ?", "ration-card"),
    ("नया राशन कार्ड बनवाने के लिए कौन से दस्तावेज़ चाहिए?", "ration-card"),
    ("How long does it take to get a new ration card?", "ration-card"),
    ("How can I get an instant e-PAN?", "pan-apply"),
    ("पैन कार्ड के लिए आवेदन कैसे करें?", "pan-apply"),
    ("Which documents are accepted as proof of address for Aadhaar update?", "aadhaar-update"),
    ("આધારમાં સરનામું કેવી રીતે બદલવું?", "aadhaar-update"),
    ("Who can apply for a voter ID with Form 6?", "voter-id"),
    ("मतदाता पहचान पत्र के लिए कौन आवेदन कर सकता है?", "voter-id"),
    ("આવકનો દાખલો મેળવવા માટે શું જોઈએ?", "income-certificate"),
    ("What is the fee for a domicile certificate?", "domicile-certificate"),
    ("અનુસૂચિત જાતિનું પ્રમાણપત્ર કેવી રીતે મેળવવું?", "caste-certificate"),
    ("नॉन क्रीमी लेयर प्रमाणपत्र के लिए कौन से दस्तावेज़ चाहिए?", "non-creamy-layer"),
    ("Who is eligible for the old age pension?", "pension"),
    ("What is One-Time Registration on the scholarship portal?", "scholarship"),
    ("What is the capital of France?", ""),
)


async def probe(question: str, expected: str, top_k: int) -> None:
    settings = get_settings()
    pool = await get_local_index().search(get_embedding(question), max(top_k, CANDIDATE_POOL))
    hits = blend(question, pool, top_k) if BLENDED else pool[:top_k]
    kept = select_relevant(hits, settings.rag_max_distance, settings.rag_relative_margin)
    kept_ids = {id(hit) for hit in kept}
    top_service = hits[0].source.split("/")[1] if hits and hits[0].source.count("/") >= 2 else "-"
    verdict = ""
    if expected:
        verdict = "OK " if top_service == expected and kept else "MISS"
    else:
        verdict = "OK " if not kept else "LEAK"
    print(f"\n[{verdict}] {question}  (expected: {expected or 'nothing'})")
    for hit in hits:
        mark = "*" if id(hit) in kept_ids else " "
        print(f"  {mark} {hit.distance:.3f}  {hit.source}")


async def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("questions", nargs="*")
    parser.add_argument("--top", type=int, default=3)
    parser.add_argument("--dense-only", action="store_true", help="skip the keyword re-ranking")
    args = parser.parse_args()
    global BLENDED
    BLENDED = not args.dense_only
    print("mode:", "dense only" if args.dense_only else "blended (dense + service keywords)")
    get_local_index().ensure_ready()
    items = [(q, "") for q in args.questions] if args.questions else list(DEFAULT_QUESTIONS)
    for question, expected in items:
        await probe(question, expected, args.top)
    print("\n* = passes the answer thresholds and would be sent to the model")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
