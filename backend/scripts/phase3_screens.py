"""Phase 3 screenshots at 390 px, driving the real flows against the running app.

Usage, from the repo root, with the frontend on :3000 and the backend on :8000:
    backend/.venv/Scripts/python backend/scripts/phase3_screens.py [out_dir]

Real provider calls made: one question per language (3 LLM calls, or none when a
question matches no official text), one off-topic question (normally no LLM call),
and two document reads of the SPECIMEN card (vision). Prints what each answer
reported (provider, fallback) so the screenshots can be described honestly.

Set PHASE3_ONLY=checklist to re-take only the checklist screens (no provider calls);
that run writes phase3_checklist_run.json and leaves phase3_run.json alone.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:3000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

QUESTIONS = [
    ("gu", "ask-gu", "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?"),
    ("hi", "ask-hi", "पैन कार्ड के लिए कौन से दस्तावेज़ चाहिए?"),
    ("en", "ask-en", "What documents do I need to update my address in Aadhaar?"),
    ("en", "ask-not-found-en", "Who won the cricket world cup in 2011?"),
]
SAMPLE_BUTTON = {"en": "Try with a sample document", "hi": "नमूना दस्तावेज़ से आज़माएँ", "gu": "નમૂના દસ્તાવેજથી અજમાવો"}
READ_BUTTON = {"en": "Read my document", "hi": "मेरा दस्तावेज़ पढ़ें", "gu": "મારો દસ્તાવેજ વાંચો"}


def new_page(browser, lang: str) -> Page:
    context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    page = context.new_page()
    page.add_init_script(f"try {{ localStorage.setItem('preferred-language', '{lang}'); }} catch (e) {{}}")
    return page


def shoot(page: Page, path: str) -> None:
    """Full-page capture with the viewport grown to the page height, so sticky bars sit
    at the real bottom instead of floating mid-page in the stitched image."""
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": 390, "height": max(844, int(height))})
    page.wait_for_timeout(300)
    page.screenshot(path=path, full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Gujarati/Hindi in the printed log
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "phase3"
    out.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []
    only_checklist = os.environ.get("PHASE3_ONLY") == "checklist"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])

        for lang, label, question in [] if only_checklist else QUESTIONS:
            page = new_page(browser, lang)
            answers: list[dict[str, object]] = []
            page.on(
                "response",
                lambda response: answers.append(response.json())
                if response.url.endswith("/api/rag/query") and response.ok
                else None,
            )
            page.goto(BASE_URL + "/ask", wait_until="networkidle")
            page.fill("#ask-input", question)
            page.keyboard.press("Enter")
            page.wait_for_function(
                "() => !document.querySelector('main [aria-busy=\"true\"]') && "
                "(document.querySelectorAll('main ol > li').length >= 2 || document.querySelector('main [role=\"alert\"]'))",
                timeout=90_000,
            )
            page.wait_for_timeout(500)
            shoot(page, str(out / f"{label}-390.png"))
            reply = answers[-1] if answers else {}
            log.append({"screen": label, "question": question, "provider": reply.get("provider"),
                        "fallback_used": reply.get("fallback_used"), "found": reply.get("found"),
                        "sources": reply.get("sources")})
            page.context.close()

        # Camera / upload: sample document in the photo editor, then the read result.
        for lang in () if only_checklist else ("gu",):
            page = new_page(browser, lang)
            page.goto(BASE_URL + "/upload", wait_until="networkidle")
            shoot(page, str(out / f"upload-camera-{lang}-390.png"))
            page.get_by_role("button", name=SAMPLE_BUTTON[lang]).click()
            page.wait_for_selector("img[src^='data:image']", timeout=20_000)
            page.wait_for_timeout(400)
            shoot(page, str(out / f"upload-editor-{lang}-390.png"))
            page.get_by_role("button", name=READ_BUTTON[lang]).click()
            page.wait_for_selector("#name", timeout=90_000)
            page.wait_for_timeout(400)
            shoot(page, str(out / f"upload-result-{lang}-390.png"))
            log.append({"screen": f"upload-result-{lang}", "name_field": page.input_value("#name")})
            page.context.close()

        # Service page chat: "Try with a sample document" -> real reading endpoint.
        if not only_checklist:
            page = new_page(browser, "gu")
            page.goto(BASE_URL + "/services/ration-card", wait_until="networkidle")
            page.get_by_role("button", name=SAMPLE_BUTTON["gu"]).click()
            page.wait_for_selector("#chat-ocr-name", timeout=90_000)
            page.wait_for_timeout(400)
            page.locator("aside").screenshot(path=str(out / "service-chat-sample-gu-390.png"))
            page.context.close()

        # Checklist, in each language, with one item ticked.
        for lang in ("gu", "hi", "en"):
            page = new_page(browser, lang)
            page.goto(BASE_URL + "/checklist/ration-card", wait_until="networkidle")
            page.locator("label[for='item-address']").click()
            page.wait_for_timeout(400)
            shoot(page, str(out / f"checklist-{lang}-390.png"))
            href = page.get_by_role("link", name="WhatsApp").get_attribute("href") or ""
            log.append({"screen": f"checklist-{lang}", "whatsapp_link_ok": href.startswith("https://wa.me/?text=")})
            page.context.close()

        browser.close()

    log_name = "phase3_checklist_run.json" if only_checklist else "phase3_run.json"
    (out / log_name).write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
