"""Smoke test for the Gemini API using the configured GEMINI_API_KEY."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from google import genai

from app.config import get_settings


def main() -> int:
    settings = get_settings()
    if not settings.gemini_api_key:
        print("ERROR: GEMINI_API_KEY is not set.")
        return 1

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents="Say 'Gemini API is active' and nothing else.",
    )
    print(response.text.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
