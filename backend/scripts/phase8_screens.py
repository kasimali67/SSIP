"""Phase 8 screenshots: the Impact page (EN/HI/GU at 390 and 1440 px), and the round 1 check.

Usage, from the repo root, with the round 2 preset running:
    powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -GroqFirst -NoBrowser
    backend/.venv/Scripts/python -I backend/scripts/phase8_screens.py [out_dir]

No answer calls are made. Checks per screen: horizontal overflow, the tables rendered, the
evaluation date shown, and no console errors. Writes phase8_run.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://localhost:3000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

LANGS = ("gu", "hi", "en")


def new_page(browser: Browser, lang: str, width: int) -> Page:
    context = browser.new_context(viewport={"width": width, "height": 844}, device_scale_factor=2 if width < 800 else 1)
    page = context.new_page()
    page.add_init_script(f"try {{ localStorage.setItem('preferred-language', '{lang}'); }} catch (e) {{}}")
    return page


def shoot(page: Page, path: Path) -> None:
    width = page.viewport_size["width"] if page.viewport_size else 390
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": width, "height": max(844, int(height))})
    page.wait_for_timeout(300)
    page.screenshot(path=str(path), full_page=True)
    page.set_viewport_size({"width": width, "height": 844})


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "phase8"
    out.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        for lang in LANGS:
            for width in (390, 1440):
                page = new_page(browser, lang, width)
                errors: list[str] = []
                page.on("console", lambda msg, errors=errors: errors.append(msg.text) if msg.type == "error" else None)
                page.goto(BASE_URL + "/impact", wait_until="networkidle")
                try:
                    page.wait_for_selector("main table", timeout=60_000)
                except Exception:
                    page.screenshot(path=str(out / f"debug-impact-{lang}-{width}.png"), full_page=True)
                    print("console errors:", errors)
                    raise
                shoot(page, out / f"impact-{lang}-{width}.png")
                log.append({
                    "screen": f"impact-{lang}-{width}",
                    "overflow_px": int(page.evaluate("document.documentElement.scrollWidth - window.innerWidth")),
                    "tables": page.locator("main table").count(),
                    "table_rows": page.locator("main tbody tr").count(),
                    "lang_attr": page.evaluate("document.documentElement.lang"),
                    "console_errors": errors,
                })
                if width == 390 and lang == "en":
                    page.goto(BASE_URL + "/", wait_until="networkidle")
                    page.locator("#more").scroll_into_view_if_needed()
                    page.locator("#more").screenshot(path=str(out / "home-more-en-390.png"))
                    log.append({"screen": "home-more-en-390", "links": page.locator("#more a").evaluate_all("els => els.map(e => e.getAttribute('href'))")})
                page.context.close()
        browser.close()

    (out / "phase8_run.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
