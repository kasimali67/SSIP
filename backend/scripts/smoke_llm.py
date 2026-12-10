"""One real call per configured LLM provider (Gemini, Groq). Prints success/failure only.

Usage (from backend/):  python scripts/smoke_llm.py
Never prints key values or the response text beyond a short length check.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import LLMProvider, get_settings  # noqa: E402
from app.services.llm import LLMUnavailable, build_provider  # noqa: E402

PROMPT = "Reply with the single word: ready"


async def main() -> int:
    settings = get_settings()
    failures = 0
    for name in (LLMProvider.GEMINI, LLMProvider.GROQ):
        provider = build_provider(name, settings)
        if provider is None:
            continue
        model = getattr(provider, "model", "?")
        if not provider.configured:
            print(f"{provider.name}: SKIPPED (no key set) model={model}")
            continue
        started = time.perf_counter()
        try:
            text = await provider.generate(system="You are a health check.", user=PROMPT)
        except LLMUnavailable as exc:
            failures += 1
            print(f"{provider.name}: FAILED model={model} reason={exc} after {time.perf_counter() - started:.2f}s")
            continue
        ok = "ready" in text.lower()
        print(f"{provider.name}: OK model={model} latency={time.perf_counter() - started:.2f}s "
              f"reply_contains_ready={ok} reply_chars={len(text)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
