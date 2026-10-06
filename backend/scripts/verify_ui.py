"""Visual verification of the frontend demo portal using Playwright (sync)."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BACKEND_DIR = Path(__file__).resolve().parents[1]
SCREENSHOTS_DIR = BACKEND_DIR / ".tmp" / "screenshots"
BASE_URL = "http://127.0.0.1:3000"

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(BACKEND_DIR / ".playwright-browsers"))

EXPECTED_BG = "rgb(3, 7, 18)"


def _normalise(value: str) -> str:
    return value.replace(" ", "").lower()


def _wait_for_text(page, text: str, timeout_s: float = 45.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            if text in page.content():
                return True
        except Exception:
            pass
        time.sleep(3)
        try:
            page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15_000)
        except Exception:
            pass
    return False


def verify_viewport(page, label: str, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15_000)

    assert _wait_for_text(page, "DEMO SANDBOX"), f"{label}: page missing 'DEMO SANDBOX'"

    bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    assert _normalise(bg) == _normalise(EXPECTED_BG), f"{label}: body bg {bg} != {EXPECTED_BG}"

    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    shot = SCREENSHOTS_DIR / f"{label}.png"
    page.screenshot(path=str(shot))
    print(f"{label}: bg={bg} screenshot={shot}")


def main() -> int:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page()
        verify_viewport(page, "desktop", 1440, 900)
        verify_viewport(page, "mobile", 390, 844)
        browser.close()
    print("VERIFY OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
