"""Phase 7 screenshots: the official knowledge base in the UI (EN/HI/GU).

Usage, from the repo root, with the round 2 preset running online:
    powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -GroqFirst -NoBrowser
    backend/.venv/Scripts/python -I backend/scripts/phase7_screens.py [out_dir]

Shows: service cards with "N documents needed" (from the official checklists), the four
checklists with links to the official pages, eligibility results, and live answers whose
source chips link to the official page. Makes 4 real answer calls (one per language plus an
English question answered from a Gujarati page). Writes phase7_run.json with what was checked.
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
SERVICES = ("ration-card", "pan-apply", "aadhaar-update", "voter-id")
QUESTIONS = {
    "gu": "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?",
    "hi": "नया राशन कार्ड बनने में कितना समय लगता है?",
    "en": "What is the fee for a new ration card?",
}
EXTRA_EN = "What is the fee for a domicile certificate?"
USEFUL = {"en": "Useful", "hi": "उपयोगी", "gu": "ઉપયોગી"}
NOT_FOUND = {"en": "Not in the official rules", "hi": "आधिकारिक नियमों में नहीं मिला", "gu": "સત્તાવાર નિયમોમાં મળ્યું નથી"}


def new_page(browser: Browser, lang: str, width: int = 390) -> Page:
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


def overflow(page: Page) -> int:
    return int(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))


def external_links(page: Page) -> list[str]:
    return page.eval_on_selector_all("main a[href^='https://']", "els => els.map(e => e.href)")


def ask(page: Page, lang: str, question: str, path: Path) -> dict[str, object]:
    page.goto(BASE_URL + "/ask", wait_until="networkidle")
    page.fill("#ask-input", question)
    page.keyboard.press("Enter")
    page.get_by_role("button", name=USEFUL[lang], exact=True).or_(page.get_by_text(NOT_FOUND[lang])).first.wait_for(timeout=90_000)
    page.wait_for_timeout(500)
    shoot(page, path)
    tags = page.locator("main article, main [data-provider]").all_inner_texts()
    return {"question": question, "links": external_links(page), "overflow_px": overflow(page), "answer_text": tags[-1][:400] if tags else ""}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "phase7"
    out.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        for lang in LANGS:
            for width in (390, 1440):
                page = new_page(browser, lang, width)
                page.goto(BASE_URL + "/", wait_until="networkidle")
                page.locator("#services").scroll_into_view_if_needed()
                shoot(page, out / f"home-{lang}-{width}.png")
                counts = page.locator("#services a").all_inner_texts()
                log.append({"screen": f"home-{lang}-{width}", "overflow_px": overflow(page), "service_cards": counts})
                page.context.close()

            page = new_page(browser, lang)
            for service in SERVICES if lang == "gu" else ("ration-card", "aadhaar-update"):
                page.goto(BASE_URL + f"/checklist/{service}", wait_until="networkidle")
                page.wait_for_selector("#required-title", timeout=15_000)
                shoot(page, out / f"checklist-{service}-{lang}-390.png")
                log.append({"screen": f"checklist-{service}-{lang}", "required": page.locator("section[aria-labelledby=required-title] li").count(),
                            "official_links": external_links(page), "overflow_px": overflow(page)})

            page.goto(BASE_URL + "/eligibility", wait_until="networkidle")
            page.wait_for_selector("main fieldset", timeout=15_000)
            for index, pick in enumerate([1, 0, None, 0, 0]):  # 18-59, Gujarat, has Aadhaar only, moved, wants ration
                labels = page.locator("main fieldset label")
                labels.nth(0 if pick is None else pick).click()
                page.locator("main").get_by_role("button").last.click()
                page.wait_for_timeout(250 if index < 4 else 500)
            shoot(page, out / f"eligibility-results-{lang}-390.png")
            log.append({"screen": f"eligibility-results-{lang}", "cards": page.locator("main ul > li.enter").count(),
                        "rule_links": external_links(page), "overflow_px": overflow(page)})

            log.append({"screen": f"ask-{lang}", **ask(page, lang, QUESTIONS[lang], out / f"ask-{lang}-390.png")})
            if lang == "en":
                log.append({"screen": "ask-en-domicile", **ask(page, lang, EXTRA_EN, out / "ask-en-domicile-390.png")})
            page.context.close()
        browser.close()

    (out / "phase7_run.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
