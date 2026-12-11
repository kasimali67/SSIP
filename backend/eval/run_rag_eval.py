"""Evaluate retrieval and answers on backend/eval/questions.jsonl.

Two parts:

1. Retrieval (every question, no API calls). The local index is searched exactly as the
   app does: 25 dense candidates, the service-keyword blend (blend.py), top 5, then the
   answer thresholds (RAG_MAX_DISTANCE, RAG_RELATIVE_MARGIN). Run twice: dense only and
   blended. Page-level metrics, because one official page is split into several chunks:
   - hit@1 / hit@5: an expected page is the first / among the top 5 results;
   - MRR: mean of 1 / rank of the first expected page (0 when not in the top 5);
   - passes gate: at least one chunk is close enough to be sent to the model;
   - correct refusal: an unanswerable question has no chunk close enough (nothing is sent);
   - latency: embedding + search + blend, in milliseconds, after one warm-up question.

2. Answers (`--live`, only the items marked "live": true, at most --max-live). Each one is
   sent to the running backend (POST /api/rag/query, the same call the app makes), so the
   LLM chain, the provider and the fallbacks are the real ones:
   - key-fact match: the answer contains one of the item's key facts (after mapping
     Devanagari and Gujarati digits to 0-9; numbers must not be part of a longer number);
   - answered: the app returned an answer with sources (found = true);
   - correct refusal: an unanswerable question got the "not in the official pages" reply;
   - latency: wall-clock time of the HTTP call, in milliseconds (answers served from the
     10-minute answer cache are excluded from latency).

Results: backend/eval/results/<date>.json and <date>.md. Nothing is rounded up; every
figure is computed from this run. Run from the repo root:

    backend/.venv/Scripts/python -I backend/eval/run_rag_eval.py            # retrieval only
    backend/.venv/Scripts/python -I backend/eval/run_rag_eval.py --live     # + live answers
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.services.embeddings import get_embedding  # noqa: E402
from app.services.rag_engine import max_cosine_distance, select_relevant  # noqa: E402
from app.services.retrieval import get_local_index  # noqa: E402
from app.services.retrieval.blend import CANDIDATE_POOL, KEYWORD_BONUS, blend  # noqa: E402

QUESTIONS = BACKEND_DIR / "eval" / "questions.jsonl"
RESULTS_DIR = BACKEND_DIR / "eval" / "results"
BACKEND_URL = "http://127.0.0.1:8000"
LANGS = ("en", "hi", "gu")

_DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")


@dataclass
class Item:
    id: str
    lang: str
    question: str
    answerable: bool
    expected_sources: list[str]
    key_facts: list[str]
    live: bool
    needs_native_review: bool


@dataclass
class RetrievalRow:
    id: str
    lang: str
    answerable: bool
    rank: int | None  # 1-based rank of the first expected page in the top 5
    passes_gate: bool
    top_sources: list[str]
    latency_ms: float


@dataclass
class LiveRow:
    id: str
    lang: str
    answerable: bool
    status: int
    provider: str = ""
    fallback_used: bool = False
    found: bool = False
    cached: bool = False
    key_fact_match: bool | None = None
    latency_ms: float = 0.0
    answer: str = ""
    sources: list[str] = field(default_factory=list)
    error: str = ""


def load_items() -> list[Item]:
    items: list[Item] = []
    for line in QUESTIONS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            items.append(Item(**json.loads(line)))
    ids = [item.id for item in items]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate ids in questions.jsonl")
    return items


def normalise(text: str) -> str:
    return text.translate(_DIGITS).lower()


def fact_in(answer: str, facts: list[str]) -> bool:
    text = normalise(answer)
    for fact in facts:
        wanted = normalise(fact)
        if wanted.replace(",", "").replace(".", "").isdigit():
            # A number must stand alone: "20" matches "Rs. 20/-" but not "200" or "20,000".
            plain = wanted.replace(",", "")
            if re.search(rf"(?<![\d.]){re.escape(plain)}(?![\d]|[.,]\d)", text.replace(",", "") if "," in wanted else text):
                return True
        elif wanted in text:
            return True
    return False


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def ratio(part: int, whole: int) -> float | None:
    return part / whole if whole else None


# ---------------------------------------------------------------- retrieval


async def retrieve(question: str, blended: bool, top_k: int) -> tuple[list[Any], list[Any], float]:
    started = time.perf_counter()
    pool = await get_local_index().search(get_embedding(question), max(top_k, CANDIDATE_POOL))
    hits = blend(question, pool, top_k) if blended else list(pool[:top_k])
    elapsed = (time.perf_counter() - started) * 1000
    settings = get_settings()
    kept = select_relevant(hits, max_cosine_distance(), settings.rag_relative_margin)
    return hits, kept, elapsed


async def run_retrieval(items: list[Item], blended: bool) -> list[RetrievalRow]:
    top_k = get_settings().rag_top_k
    await retrieve("warm-up question about documents", blended, top_k)
    rows: list[RetrievalRow] = []
    for item in items:
        hits, kept, elapsed = await retrieve(item.question, blended, top_k)
        sources = [hit.source for hit in hits]
        rank = next((i + 1 for i, source in enumerate(sources) if source in item.expected_sources), None)
        rows.append(RetrievalRow(item.id, item.lang, item.answerable, rank, bool(kept), sources, round(elapsed, 2)))
    return rows


def retrieval_summary(rows: list[RetrievalRow]) -> dict[str, Any]:
    answerable = [row for row in rows if row.answerable]
    unanswerable = [row for row in rows if not row.answerable]
    latencies = [row.latency_ms for row in rows]
    return {
        "n": len(rows),
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "hit_at_1": ratio(sum(1 for r in answerable if r.rank == 1), len(answerable)),
        "hit_at_5": ratio(sum(1 for r in answerable if r.rank is not None), len(answerable)),
        "mrr": (sum(1 / r.rank for r in answerable if r.rank) / len(answerable)) if answerable else None,
        "answerable_passes_gate": ratio(sum(1 for r in answerable if r.passes_gate), len(answerable)),
        "correct_refusal": ratio(sum(1 for r in unanswerable if not r.passes_gate), len(unanswerable)),
        "latency_ms_median": statistics.median(latencies) if latencies else None,
        "latency_ms_p90": percentile(latencies, 0.9),
    }


def by_language(rows: list[Any], summarise: Any) -> dict[str, Any]:
    groups: dict[str, list[Any]] = defaultdict(list)
    for row in rows:
        groups[row.lang].append(row)
    return {"all": summarise(rows), **{lang: summarise(groups[lang]) for lang in LANGS if groups[lang]}}


# ---------------------------------------------------------------- live answers


def run_live(items: list[Item], max_live: int, pause: float) -> tuple[list[LiveRow], dict[str, Any] | None]:
    import httpx

    chosen = [item for item in items if item.live][:max_live]
    rows: list[LiveRow] = []
    health: dict[str, Any] | None = None
    with httpx.Client(base_url=BACKEND_URL, timeout=120.0) as client:
        try:
            response = client.get("/health")
            health = response.json() if response.status_code == 200 else {"status_code": response.status_code}
        except httpx.HTTPError as exc:
            raise SystemExit(f"backend not reachable at {BACKEND_URL}: {type(exc).__name__}") from exc
        for index, item in enumerate(chosen):
            if index:
                time.sleep(pause)
            started = time.perf_counter()
            try:
                response = client.post("/api/rag/query", json={"question": item.question, "language": item.lang})
            except httpx.HTTPError as exc:
                rows.append(LiveRow(item.id, item.lang, item.answerable, 0, error=type(exc).__name__))
                continue
            elapsed = round((time.perf_counter() - started) * 1000, 1)
            if response.status_code != 200:
                rows.append(LiveRow(item.id, item.lang, item.answerable, response.status_code, latency_ms=elapsed,
                                    error=response.text[:200]))
                continue
            body = response.json()
            found = bool(body.get("found", True))
            row = LiveRow(
                item.id, item.lang, item.answerable, 200,
                provider=str(body.get("provider", "")),
                fallback_used=bool(body.get("fallback_used", False)),
                found=found,
                cached=bool(body.get("cached", False)),
                latency_ms=elapsed,
                answer=str(body.get("answer", "")),
                sources=list(body.get("sources", [])),
            )
            if item.answerable:
                row.key_fact_match = found and fact_in(row.answer, item.key_facts)
            rows.append(row)
            print(f"  live {item.id}: status 200, provider {row.provider}, found {found}, {elapsed:.0f} ms")
    return rows, health


def live_summary(rows: list[LiveRow]) -> dict[str, Any]:
    ok = [row for row in rows if row.status == 200]
    answerable = [row for row in ok if row.answerable]
    unanswerable = [row for row in ok if not row.answerable]
    latencies = [row.latency_ms for row in ok if not row.cached]
    providers: dict[str, int] = defaultdict(int)
    for row in ok:
        providers[row.provider] += 1
    return {
        "n_sent": len(rows),
        "n_ok": len(ok),
        "n_errors": len(rows) - len(ok),
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "answered": ratio(sum(1 for r in answerable if r.found), len(answerable)),
        "key_fact_match": ratio(sum(1 for r in answerable if r.key_fact_match), len(answerable)),
        "correct_refusal": ratio(sum(1 for r in unanswerable if not r.found), len(unanswerable)),
        "fallback_used": sum(1 for r in ok if r.fallback_used),
        "providers": dict(providers),
        "latency_ms_median": statistics.median(latencies) if latencies else None,
        "latency_ms_p90": percentile(latencies, 0.9),
    }


def by_provider(rows: list[LiveRow]) -> dict[str, Any]:
    groups: dict[str, list[LiveRow]] = defaultdict(list)
    for row in rows:
        if row.status == 200:
            groups[row.provider or "unknown"].append(row)
    return {provider: live_summary(group) for provider, group in sorted(groups.items())}


# ---------------------------------------------------------------- report


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_DIR, capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def pct(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.1f}%"


def num(value: float | None, digits: int = 3) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def ms(value: float | None) -> str:
    return "-" if value is None else f"{value:.0f} ms"


def markdown(report: dict[str, Any]) -> str:
    meta = report["meta"]
    lines = [
        f"# RAG evaluation, {meta['date']}",
        "",
        f"Run at {meta['run_at']} on commit `{meta['commit']}`. Questions: {meta['n_questions']} "
        f"({meta['n_answerable']} answerable, {meta['n_unanswerable']} unanswerable) in English, Hindi and Gujarati, "
        f"from `backend/eval/questions.jsonl`. Knowledge base: {meta['index_chunks']} chunks from the official pages in "
        f"`backend/data/kb/`. Embeddings: `{meta['embedding_model']}`. Thresholds: max distance {meta['max_distance']}, "
        f"relative margin {meta['relative_margin']}, top {meta['top_k']}, keyword bonus {meta['keyword_bonus']}.",
        "",
        "Hindi and Gujarati questions were written by the developer and still need review by a native speaker.",
        "",
        "## Retrieval (all questions, no API calls)",
        "",
        "Page level: a hit means a chunk of the expected official page is in that position.",
        "",
        "| Mode | Language | N | hit@1 | hit@5 | MRR | Sent to model (answerable) | Correct refusal (unanswerable) | Median latency | p90 latency |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for mode in ("dense", "blended"):
        for lang, s in report["retrieval"][mode].items():
            lines.append(
                f"| {mode} | {lang} | {s['n']} | {pct(s['hit_at_1'])} | {pct(s['hit_at_5'])} | {num(s['mrr'])} | "
                f"{pct(s['answerable_passes_gate'])} | {pct(s['correct_refusal'])} | {ms(s['latency_ms_median'])} | {ms(s['latency_ms_p90'])} |"
            )
    live = report.get("live")
    lines += ["", "## Answers (live subset)", ""]
    if not live:
        lines.append("Not run in this report (`--live` was not given).")
    else:
        lines += [
            f"{live['by_language']['all']['n_sent']} questions marked `live` were sent to the running backend "
            f"(POST /api/rag/query). The free-tier limit for this phase is about 20 real calls, so this is a subset, "
            f"not the full set. Backend: profile `{live['health'].get('profile', '?')}`, preset `{live['health'].get('preset', '?')}`.",
            "",
            "| Language | Sent | OK | Answered (answerable) | Key fact in answer | Correct refusal | Fallback used | Median latency | p90 latency |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for lang, s in live["by_language"].items():
            lines.append(
                f"| {lang} | {s['n_sent']} | {s['n_ok']} | {pct(s['answered'])} | {pct(s['key_fact_match'])} | "
                f"{pct(s['correct_refusal'])} | {s['fallback_used']} | {ms(s['latency_ms_median'])} | {ms(s['latency_ms_p90'])} |"
            )
        lines += ["", "| Provider | Answers | Key fact in answer | Median latency |", "|---|---|---|---|"]
        for provider, s in live["by_provider"].items():
            lines.append(f"| {provider} | {s['n_ok']} | {pct(s['key_fact_match'])} | {ms(s['latency_ms_median'])} |")
        lines += ["", "Provider `none` means retrieval found nothing close enough, so no model was called."]
    lines += [
        "",
        "## Misses",
        "",
        "Answerable questions whose expected page was not in the blended top 5:",
        "",
    ]
    misses = [row for row in report["retrieval_rows"]["blended"] if row["answerable"] and row["rank"] is None]
    lines += [f"- {row['id']}: top result `{row['top_sources'][0] if row['top_sources'] else '-'}`" for row in misses] or ["- none"]
    leaks = [row for row in report["retrieval_rows"]["blended"] if not row["answerable"] and row["passes_gate"]]
    lines += ["", "Unanswerable questions that still passed the retrieval gate (the model must refuse them):", ""]
    lines += [f"- {row['id']}: `{row['top_sources'][0]}`" for row in leaks] or ["- none"]
    return "\n".join(lines) + "\n"


async def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--live", action="store_true", help="also send the 'live' items to the running backend")
    parser.add_argument("--max-live", type=int, default=20, help="most live calls (free-tier budget)")
    parser.add_argument("--pause", type=float, default=4.0, help="seconds between live calls")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"))
    args = parser.parse_args()

    items = load_items()
    settings = get_settings()
    index = get_local_index()
    index.ensure_ready()
    known = {str(chunk["source"]) for chunk in index._chunks}  # noqa: SLF001 - read-only check
    missing = sorted({s for item in items for s in item.expected_sources} - known)
    if missing:
        raise SystemExit(f"expected sources not in the index: {missing}")

    report: dict[str, Any] = {
        "meta": {
            "date": args.date,
            "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": git_commit(),
            "n_questions": len(items),
            "n_answerable": sum(1 for i in items if i.answerable),
            "n_unanswerable": sum(1 for i in items if not i.answerable),
            "n_per_language": {lang: sum(1 for i in items if i.lang == lang) for lang in LANGS},
            "n_needs_native_review": sum(1 for i in items if i.needs_native_review),
            "index_chunks": index.stats()["chunks"],
            "index_pages": len(known),
            "embedding_model": settings.embeddings_model,
            "max_distance": max_cosine_distance(),
            "relative_margin": settings.rag_relative_margin,
            "top_k": settings.rag_top_k,
            "candidate_pool": CANDIDATE_POOL,
            "keyword_bonus": KEYWORD_BONUS,
        },
        "retrieval": {},
        "retrieval_rows": {},
    }
    for mode, blended in (("dense", False), ("blended", True)):
        rows = await run_retrieval(items, blended)
        report["retrieval"][mode] = by_language(rows, retrieval_summary)
        report["retrieval_rows"][mode] = [row.__dict__ for row in rows]
        s = report["retrieval"][mode]["all"]
        print(f"{mode:8s} hit@1 {pct(s['hit_at_1'])}  hit@5 {pct(s['hit_at_5'])}  MRR {num(s['mrr'])}  "
              f"refusal {pct(s['correct_refusal'])}  median {ms(s['latency_ms_median'])}")

    if args.live:
        live_rows, health = run_live(items, args.max_live, args.pause)
        report["live"] = {
            "health": health or {},
            "by_language": by_language(live_rows, live_summary),
            "by_provider": by_provider(live_rows),
            "rows": [row.__dict__ for row in live_rows],
        }
        s = report["live"]["by_language"]["all"]
        print(f"live     answered {pct(s['answered'])}  key fact {pct(s['key_fact_match'])}  "
              f"refusal {pct(s['correct_refusal'])}  median {ms(s['latency_ms_median'])}  providers {s['providers']}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_json = RESULTS_DIR / f"{args.date}.json"
    out_md = RESULTS_DIR / f"{args.date}.md"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(markdown(report), encoding="utf-8")
    print(f"wrote {out_json.relative_to(REPO_DIR)} and {out_md.relative_to(REPO_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
