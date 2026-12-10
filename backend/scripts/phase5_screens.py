"""Phase 5 screenshots (round 2 features) at 390 px in EN/HI/GU, plus PWA checks.

Usage, from the repo root, with the round 2 preset running offline (no provider calls):
    powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -Offline -NoBrowser
    backend/.venv/Scripts/python backend/scripts/phase5_screens.py [out_dir]

The chat answer comes from the saved demo outputs (DEMO_OFFLINE), so this script makes no
LLM call. Feedback clicks are real POSTs to /api/feedback (stored in the demo SQLite file).
Writes phase5_run.json next to the screenshots with what was checked.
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
FIRST_CHIP = {
    "en": "What documents do I need for a ration card?",
    "hi": "राशन कार्ड के लिए कौन से दस्तावेज़ चाहिए?",
    "gu": "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?",
}
USEFUL = {"en": "Useful", "hi": "उपयोगी", "gu": "ઉપયોગી"}
# Specimen data only. The Gujarati address shows the "write by hand" note in the PDF page.
ADDRESS = {"en": "12 Specimen Street, Demo Nagar", "hi": "12 Specimen Street, Demo Nagar", "gu": "૧૨, નમૂના શેરી, ડેમો નગર"}


def new_page(browser: Browser, lang: str, width: int = 390) -> Page:
    context = browser.new_context(viewport={"width": width, "height": 844}, device_scale_factor=2)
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


def seed_application(page: Page, lang: str, ref: str | None) -> None:
    state = {
        "serviceId": "ration-card",
        "fields": {"fullName": "Specimen Kumar Patel", "familyMembers": "4", "address": ADDRESS[lang], "mobile": "9000000000"},
        "step": 4 if ref else 2,
        "paymentStatus": "paid" if ref else "pending",
        "workerStatus": "idle",
        "refId": ref,
    }
    page.evaluate("(s) => sessionStorage.setItem('enigmadoc.application', JSON.stringify(s))", state)


def round1_check(out: Path) -> int:
    """PHASE5_ONLY=round1 with the round 1 preset running: no round 2 feature may show."""
    result: dict[str, object] = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        page = new_page(browser, "en", width=1440)
        page.goto(BASE_URL + "/", wait_until="networkidle")
        page.wait_for_timeout(1500)
        result["manifest_link"] = page.locator("link[rel=manifest]").count()
        result["service_workers"] = page.evaluate("() => navigator.serviceWorker.getRegistrations().then(r => r.length)")
        result["more_help_section"] = page.locator("#more").count()
        result["nav_links"] = page.locator("header nav a").all_inner_texts()
        for route in ("/eligibility", "/track", "/services/ration-card/prefill"):
            page.goto(BASE_URL + route, wait_until="networkidle")
            page.wait_for_timeout(800)
            result[route] = "coming soon" if page.get_by_text("Coming soon").count() else "VISIBLE"
        browser.close()
    (out / "phase5_round1_check.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "phase5"
    out.mkdir(parents=True, exist_ok=True)
    log: list[dict[str, object]] = []

    if os.environ.get("PHASE5_ONLY") == "round1":
        return round1_check(out)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])

        for lang in LANGS:
            page = new_page(browser, lang)

            # Home: "More help" section with the round 2 links.
            page.goto(BASE_URL + "/", wait_until="networkidle")
            page.wait_for_selector("#more", timeout=15_000)
            page.locator("#more").scroll_into_view_if_needed()
            shoot(page, out / f"home-{lang}-390.png")
            log.append({"screen": f"home-{lang}", "overflow_px": overflow(page)})

            # Eligibility: first question, then answer all five and show the results.
            page.goto(BASE_URL + "/eligibility", wait_until="networkidle")
            page.wait_for_selector("main fieldset", timeout=15_000)
            shoot(page, out / f"eligibility-q1-{lang}-390.png")
            picks = [1, 0, None, 0, 0]  # 18-59, Gujarat yes, has Aadhaar only, moved yes, food grain yes
            for index, pick in enumerate(picks):
                labels = page.locator("main fieldset label")
                if pick is None:
                    labels.nth(0).click()  # Aadhaar card
                else:
                    labels.nth(pick).click()
                page.locator("main").get_by_role("button").last.click()
                page.wait_for_timeout(250 if index < 4 else 500)
            shoot(page, out / f"eligibility-results-{lang}-390.png")
            log.append({"screen": f"eligibility-results-{lang}", "cards": page.locator("main ul > li.enter").count(), "overflow_px": overflow(page)})

            # Ask + feedback (saved demo answer, offline).
            page.goto(BASE_URL + "/ask", wait_until="networkidle")
            page.fill("#ask-input", FIRST_CHIP[lang])
            page.keyboard.press("Enter")
            page.get_by_role("button", name=USEFUL[lang], exact=True).wait_for(timeout=60_000)
            page.get_by_role("button", name=USEFUL[lang], exact=True).click()
            page.wait_for_selector("main [role='status']", timeout=15_000)
            shoot(page, out / f"ask-feedback-{lang}-390.png")
            log.append({"screen": f"ask-feedback-{lang}", "thanks": page.locator("main [role='status']").last.inner_text()})

            # Practice PDF (from the service form details).
            page.goto(BASE_URL + "/", wait_until="networkidle")
            seed_application(page, lang, None)
            page.goto(BASE_URL + "/services/ration-card/prefill", wait_until="networkidle")
            page.wait_for_selector("a[download]", timeout=20_000)
            shoot(page, out / f"prefill-{lang}-390.png")
            log.append({"screen": f"prefill-{lang}", "download": page.locator("a[download]").get_attribute("download"),
                        "handwrite_note": page.locator("main p:has(svg.lucide-pen-line)").count() > 0, "overflow_px": overflow(page)})

            # Demo acknowledgement adds the tracker entry; then mark "Documents ready".
            seed_application(page, lang, f"DEMO-5{LANGS.index(lang)}21")
            page.goto(BASE_URL + "/services/ration-card/receipt", wait_until="networkidle")
            page.wait_for_selector("main a[href='/track']", timeout=15_000)
            shoot(page, out / f"ack-round2-{lang}-390.png")
            page.goto(BASE_URL + "/track", wait_until="networkidle")
            page.locator("main ol button").first.click()
            page.wait_for_timeout(300)
            shoot(page, out / f"tracker-{lang}-390.png")
            log.append({"screen": f"tracker-{lang}", "entries": page.locator("main ul > li.enter").count(), "overflow_px": overflow(page)})

            # Offline fallback page.
            page.goto(BASE_URL + "/offline.html", wait_until="networkidle")
            shoot(page, out / f"offline-{lang}-390.png")
            log.append({"screen": f"offline-{lang}", "first_heading": page.locator("section h1").first.inner_text()})
            page.context.close()

        # PWA: manifest link and service worker in the round 2 preset.
        page = new_page(browser, "en")
        page.goto(BASE_URL + "/", wait_until="networkidle")
        page.wait_for_function("() => !!document.querySelector('link[rel=manifest]')", timeout=15_000)
        registered = page.evaluate(
            "() => navigator.serviceWorker.ready.then(r => r.active ? r.active.scriptURL : null)"
        )
        manifest = page.evaluate("() => fetch('/manifest.webmanifest').then(r => r.json())")
        log.append({"check": "pwa", "service_worker": registered, "manifest_name": manifest.get("name"),
                    "icons": [icon["src"] for icon in manifest.get("icons", [])]})
        page.context.close()
        browser.close()

    (out / "phase5_run.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
