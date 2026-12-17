"""Run the backend on :8000 with the same settings as scripts/start-demo.ps1, in this process.

Meant to be started as a background task by the agent (no new window, no Start-Process),
and stopped by stopping that task. The working directory is switched to backend/ so the
app finds its own configuration exactly as start-demo.ps1 does; this script does not read
any configuration file itself.

Usage, from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/serve_backend.py                # online
    backend/.venv/Scripts/python -I backend/scripts/serve_backend.py --groq-first   # Groq, then Gemini
    backend/.venv/Scripts/python -I backend/scripts/serve_backend.py --offline      # saved answers only
    backend/.venv/Scripts/python -I backend/scripts/serve_backend.py --preset round2
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--groq-first", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--preset", choices=("round1", "round2"), default="round1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    # Same process environment as start-demo.ps1 (lines "Demo settings for the two child processes").
    os.environ["APP_PROFILE"] = "demo"
    os.environ["FEATURE_PRESET"] = args.preset
    os.environ["DEMO_CACHE_RECORD"] = "true" if args.record else "false"
    os.environ["DEMO_OFFLINE"] = "true" if args.offline else "false"
    if args.groq_first:
        os.environ["LLM_PRIMARY"] = "groq"
        os.environ["LLM_FALLBACK"] = "gemini"

    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
