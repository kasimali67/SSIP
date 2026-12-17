"""Record the round 1 demo story's answers into backend/data/demo_cache/.

The questions are the Ask page's suggestion chips (frontend/lib/i18n/*.ts, keys
ask.suggest.1-3) in English, Hindi and Gujarati, plus one question that must be refused.
A test (tests/test_demo_story.py) keeps this list and the chips identical, because the
saved answers are looked up by the exact question text.

Usage, from the repo root:
    # 1. No provider calls: show which official texts each question retrieves.
    backend/.venv/Scripts/python backend/scripts/record_demo_cache.py --check-retrieval
    # 2. Live: start the backend with DEMO_CACHE_RECORD=true, then
    backend/.venv/Scripts/python backend/scripts/record_demo_cache.py --record

Chips listed in NOT_SAVED (below) are skipped by --record unless named in --only.
--record makes one real LLM call per question that matches official text (9 at most)
and writes a summary (provider, fallback, found, sources, seconds) to
docs/demo/recording-<date>.json. Answers themselves are written by the backend.
--only en:ask.suggest.2 hi:ask.suggest.3 ... limits the run to those questions (the
summary then goes to recording-<date>-partial.json).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

BACKEND_URL = os.environ.get("DEMO_BACKEND_URL", "http://127.0.0.1:8000")

# (language, chip key or "refuse", question). Must match the UI chips character for character.
DEMO_QUESTIONS: list[tuple[str, str, str]] = [
    ("en", "ask.suggest.1", "What documents do I need for a ration card?"),
    ("en", "ask.suggest.2", "How long does it take to get a new ration card?"),
    ("en", "ask.suggest.3", "What is the fee for a new ration card?"),
    ("hi", "ask.suggest.1", "राशन कार्ड के लिए कौन से दस्तावेज़ चाहिए?"),
    ("hi", "ask.suggest.2", "नया राशन कार्ड बनने में कितना समय लगता है?"),
    ("hi", "ask.suggest.3", "नए राशन कार्ड की फ़ीस कितनी है?"),
    ("gu", "ask.suggest.1", "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?"),
    ("gu", "ask.suggest.2", "નવું રેશન કાર્ડ મળવામાં કેટલો સમય લાગે?"),
    ("gu", "ask.suggest.3", "નવા રેશન કાર્ડની ફી કેટલી છે?"),
    ("en", "refuse", "Who won the cricket world cup in 2011?"),
]

# Chips whose saved answer was removed and is not re-recorded by a plain --record run.
# Saved answers are real model output and are never edited by hand, so a wrong answer is
# deleted instead. Naming the chip in --only records it again on purpose.
NOT_SAVED: dict[tuple[str, str], str] = {
    ("hi", "ask.suggest.3"): (
        "2026-12-17: two recordings (2026-12-11) called the Antyodaya category 'अत्यधिक' "
        "(excessive) instead of 'अंत्योदय'; the answer was removed from the demo cache."
    ),
}


async def check_retrieval() -> list[dict[str, object]]:
    from app.core.config import Settings
    from app.services.embeddings import get_embedding
    from app.services.rag_engine import select_relevant
    from app.services.retrieval import get_retriever
    from app.services.retrieval.blend import CANDIDATE_POOL, blend

    settings = Settings(_env_file=None)  # type: ignore[call-arg]  # defaults only: no keys needed
    retriever = get_retriever(settings)
    rows: list[dict[str, object]] = []
    for lang, key, question in DEMO_QUESTIONS:
        pool = await retriever.search(get_embedding(question), max(settings.rag_top_k, CANDIDATE_POOL))
        matches = blend(question, pool, settings.rag_top_k)  # same as the app (rag_engine._retrieve)
        kept = select_relevant(matches, settings.rag_max_distance, settings.rag_relative_margin)
        rows.append({
            "lang": lang,
            "key": key,
            "question": question,
            "top": [(m.source, round(m.distance, 3)) for m in matches[:3]],
            "cited": [m.source for m in kept],
        })
    return rows


def record(questions: list[tuple[str, str, str]]) -> list[dict[str, object]]:
    import httpx

    rows: list[dict[str, object]] = []
    with httpx.Client(base_url=BACKEND_URL, timeout=90.0) as client:
        health = client.get("/health").json()
        print(f"backend: profile={health['profile']} llm_chain={health['providers']['llm_chain']} "
              f"demo_offline={health.get('demo_offline')}")
        for lang, key, question in questions:
            started = time.perf_counter()
            response = client.post("/api/rag/query", json={"question": question, "language": lang})
            seconds = round(time.perf_counter() - started, 2)
            body = response.json()
            rows.append({
                "lang": lang,
                "key": key,
                "question": question,
                "status": response.status_code,
                "provider": body.get("provider"),
                "fallback_used": body.get("fallback_used"),
                "found": body.get("found"),
                "sources": body.get("sources"),
                "seconds": seconds,
            })
        rows.append({"demo_cache_entries_after": client.get("/health").json().get("demo_cache_entries")})
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-retrieval", action="store_true")
    mode.add_argument("--record", action="store_true")
    parser.add_argument("--only", nargs="+", metavar="LANG:KEY", help="e.g. hi:ask.suggest.3")
    args = parser.parse_args()

    questions = [q for q in DEMO_QUESTIONS if (q[0], q[1]) not in NOT_SAVED]
    if args.only:
        wanted = set(args.only)
        questions = [q for q in DEMO_QUESTIONS if f"{q[0]}:{q[1]}" in wanted]
        if len(questions) != len(wanted):
            parser.error(f"unknown --only entries; choose from {[f'{q[0]}:{q[1]}' for q in DEMO_QUESTIONS]}")

    if args.check_retrieval:
        rows = asyncio.run(check_retrieval())
    else:
        rows = record(questions)
        suffix = "-partial" if args.only else ""
        out = ROOT / "docs" / "demo" / f"recording-{date.today().isoformat()}{suffix}.json"
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"summary written to {out.relative_to(ROOT)}")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
