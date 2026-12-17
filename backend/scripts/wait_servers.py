"""Wait until the backend (:8000/health) and frontend (:3000) answer, then print the same
report as scripts/start-demo.ps1. Standard library only.

Usage, from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/wait_servers.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

BACKEND = "http://127.0.0.1:8000/health"
FRONTEND = "http://127.0.0.1:3000/"
TIMEOUT_SECONDS = 150


def fetch(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:  # noqa: S310 (localhost only)
            return bytes(response.read())
    except (urllib.error.URLError, OSError):
        return None


def wait(url: str, deadline: float) -> bytes | None:
    while time.monotonic() < deadline:
        body = fetch(url)
        if body is not None:
            return body
        time.sleep(1)
    return None


def main() -> int:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    health_raw = wait(BACKEND, deadline)
    if health_raw is None:
        print("backend: no answer")
        return 1
    if wait(FRONTEND, deadline) is None:
        print("frontend: no answer")
        return 1
    health = json.loads(health_raw)
    providers = health.get("providers", {})
    print(f"Profile / preset : {health.get('profile')} / {health.get('preset')}")
    print(f"AI answers       : {' -> '.join(providers.get('llm_chain', []))}")
    print(f"Document reading : {' -> '.join(providers.get('ocr_chain', []))}")
    print(f"Saved answers    : {health.get('demo_cache_entries')}")
    print(f"Knowledge chunks : {health.get('index_size')}")
    print(f"Offline          : {health.get('demo_offline')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
