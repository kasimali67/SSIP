"""Phase 6 browser check: streamed answers on /ask, request ids, error shape, upload checks.

Usage, from the repo root, with the round 2 preset running offline (no provider calls):
    powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -Offline -NoBrowser
    backend/.venv/Scripts/python backend/scripts/phase6_check.py [out_dir]

Offline, the providers are skipped, so /api/rag/stream replays the saved demo answer over SSE.
Writes phase6_run.json next to the screenshots with what was checked.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Browser, Page, Response, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://localhost:3000")
API_URL = os.environ.get("VERIFY_API_URL", "http://localhost:8000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

QUESTION = {
    "en": "What documents do I need for a ration card?",
    "hi": "राशन कार्ड के लिए कौन से दस्तावेज़ चाहिए?",
    "gu": "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?",
}
USEFUL = {"en": "Useful", "hi": "उपयोगी", "gu": "ઉપયોગી"}


def new_page(browser: Browser, lang: str, width: int) -> Page:
    context = browser.new_context(viewport={"width": width, "height": 844}, device_scale_factor=2 if width < 800 else 1)
    page = context.new_page()
    page.add_init_script(f"try {{ localStorage.setItem('preferred-language', '{lang}'); }} catch (e) {{}}")
    return page


def ask(page: Page, lang: str) -> dict[str, object]:
    seen: list[Response] = []
    page.on("response", lambda r: seen.append(r) if "/api/rag/" in r.url else None)
    page.goto(BASE_URL + "/ask", wait_until="networkidle")
    page.fill("#ask-input", QUESTION[lang])
    page.keyboard.press("Enter")
    page.get_by_role("button", name=USEFUL[lang], exact=True).wait_for(timeout=60_000)
    page.wait_for_timeout(400)
    stream = [r for r in seen if r.url.endswith("/api/rag/stream")]
    return {
        "stream_requests": len(stream),
        "stream_status": stream[0].status if stream else None,
        "stream_content_type": stream[0].headers.get("content-type") if stream else None,
        "stream_request_id": bool(stream and stream[0].headers.get("x-request-id")),
        "query_fallback_requests": len([r for r in seen if r.url.endswith("/api/rag/query")]),
        "overflow_px": int(page.evaluate("document.documentElement.scrollWidth - window.innerWidth")),
    }


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "phase6"
    out.mkdir(parents=True, exist_ok=True)
    log: dict[str, object] = {"base_url": BASE_URL, "screens": []}
    screens: list[dict[str, object]] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        for lang in ("en", "hi", "gu"):
            for width in (390, 1440):
                page = new_page(browser, lang, width)
                row = {"screen": f"ask-stream-{lang}-{width}", **ask(page, lang)}
                # Grow the viewport to the page height first, so the sticky header stays on top.
                page.evaluate("window.scrollTo(0, 0)")
                height = int(page.evaluate("document.documentElement.scrollHeight"))
                page.set_viewport_size({"width": width, "height": max(844, height)})
                page.wait_for_timeout(300)
                page.screenshot(path=str(out / f"ask-stream-{lang}-{width}.png"), full_page=True)
                screens.append(row)
                page.context.close()

        api = pw.request.new_context(base_url=API_URL)
        cfg = api.get("/api/config", headers={"X-Request-ID": "phase6-check-0001"})
        log["config_request_id_echo"] = cfg.headers.get("x-request-id")
        bad = api.post(
            "/api/ocr/extract",
            multipart={"file": {"name": "note.png", "mimeType": "image/png", "buffer": b"this is not an image"}},
        )
        body = bad.json()
        log["renamed_text_upload"] = {
            "status": bad.status,
            "keys": sorted(body.keys()),
            "message": body.get("message"),
            "has_request_id": bool(body.get("details", {}).get("request_id")),
        }
        api.dispose()
        browser.close()
    log["screens"] = screens
    (out / "phase6_run.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    ok = all(s["stream_requests"] == 1 and s["stream_status"] == 200 for s in screens)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
