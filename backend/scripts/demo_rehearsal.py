"""Rehearse the round 1 demo story end to end in a 390 px browser and time every step.

Usage, from the repo root, with the demo running (scripts/start-demo.ps1):
    backend/.venv/Scripts/python backend/scripts/demo_rehearsal.py online
    backend/.venv/Scripts/python backend/scripts/demo_rehearsal.py offline   # after start-demo.ps1 -Offline

Steps (the same as docs/DEMO_SCRIPT.md): language picker -> home -> ration card service ->
sample document read in the chat -> confirm -> sandbox check -> document checklist ->
three questions (Gujarati, Hindi, English chips) -> one question that must be refused ->
Reset demo. Screenshots go to docs/screenshots/demo/<label>/, timings and what each
answer reported (provider, fallback, found) to docs/screenshots/demo/<label>/rehearsal.json.

Real provider calls in the online run: one document read (vision) and up to three answers.
The offline run makes none.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:3000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

# Which chip is asked in which language (the recorded demo story).
STORY_QUESTIONS = [("gu", "ask.suggest.1"), ("hi", "ask.suggest.2"), ("en", "ask.suggest.3")]
REFUSED_QUESTION = "Who won the cricket world cup in 2011?"


def dictionary(lang: str) -> dict[str, str]:
    source = (ROOT / "frontend" / "lib" / "i18n" / f"{lang}.ts").read_text(encoding="utf-8")
    return dict(re.findall(r'^\s*"([a-zA-Z0-9_.]+)":\s*"((?:[^"\\]|\\.)*)"', source, flags=re.MULTILINE))


def shoot(page: Page, path: Path) -> None:
    """Full-page capture with the viewport grown to the page height (sticky bars stay at the bottom)."""
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": 390, "height": max(844, int(height))})
    page.wait_for_timeout(300)
    page.screenshot(path=str(path), full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})


def switch_language(page: Page, lang: str) -> None:
    page.locator("header button[aria-haspopup='menu']").first.click()
    page.locator(f"[role='menuitem'][lang='{lang}']").click()
    page.wait_for_function(f"document.documentElement.lang === '{lang}'", timeout=10_000)


def wait_for_answer(page: Page, count: int) -> None:
    page.wait_for_function(
        "n => !document.querySelector('main [aria-busy=\"true\"]') && "
        "(document.querySelectorAll('main ol > li').length >= n || document.querySelector('main [role=\"alert\"]'))",
        arg=count,
        timeout=90_000,
    )
    page.wait_for_timeout(500)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    label = sys.argv[1] if len(sys.argv) > 1 else "online"
    out = ROOT / "docs" / "screenshots" / "demo" / label
    out.mkdir(parents=True, exist_ok=True)
    words = {lang: dictionary(lang) for lang in ("en", "hi", "gu")}
    steps: list[dict[str, Any]] = []
    answers: list[dict[str, Any]] = []
    started = time.perf_counter()

    def step(name: str, began: float, **extra: Any) -> None:
        steps.append({"step": name, "seconds": round(time.perf_counter() - began, 2), **extra})
        print(f"{name:<28} {steps[-1]['seconds']:>6.2f} s {extra if extra else ''}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        page = context.new_page()
        page.on(
            "response",
            lambda response: answers.append(response.json())
            if response.url.endswith("/api/rag/query") and response.ok
            else None,
        )
        ocr_replies: list[dict[str, Any]] = []
        page.on(
            "response",
            lambda response: ocr_replies.append(response.json())
            if "/api/ocr" in response.url and response.ok and response.request.method == "POST"
            else None,
        )

        # 1. First visit: language picker, choose Gujarati.
        t0 = time.perf_counter()
        page.goto(BASE_URL + "/", wait_until="networkidle")
        page.get_by_role("dialog").wait_for()
        shoot(page, out / "01-language-picker.png")
        page.locator("[role='radio'][lang='gu']").click()
        page.get_by_role("button", name=words["gu"]["picker.continue"]).click()
        page.wait_for_function("document.documentElement.lang === 'gu'")
        page.wait_for_timeout(400)
        shoot(page, out / "02-home-gu.png")
        step("language picker -> home", t0)

        # 2. Ration card service; the chat reads the SPECIMEN sample document.
        t0 = time.perf_counter()
        page.goto(BASE_URL + "/services/ration-card", wait_until="networkidle")
        shoot(page, out / "03-service-gu.png")
        page.get_by_role("button", name=words["gu"]["chat.trySample"]).click()
        page.wait_for_selector("#chat-ocr-name", timeout=90_000)
        page.wait_for_timeout(400)
        page.locator("aside").screenshot(path=str(out / "04-chat-document-read-gu.png"))
        read = ocr_replies[-1] if ocr_replies else {}
        step("sample document read", t0, read_name=page.input_value("#chat-ocr-name"),
             provider=read.get("ocr_provider"), is_demo=read.get("is_demo"))

        # 3. Confirm -> form filled -> sandbox check (any 6 digits, "simulate match").
        t0 = time.perf_counter()
        page.get_by_role("button", name=words["gu"]["chat.confirm"]).click()
        for index in range(6):
            page.get_by_label(words["gu"]["chat.otp.digit"].replace("{n}", str(index + 1)), exact=True).fill(str(index + 1))
        page.get_by_role("button", name=words["gu"]["chat.otp.match"]).click()
        page.wait_for_timeout(800)
        page.locator("aside").screenshot(path=str(out / "05-chat-confirmed-gu.png"))
        shoot(page, out / "06-service-form-filled-gu.png")
        step("confirm + sandbox check", t0)

        # 4. Document checklist: tick one item.
        t0 = time.perf_counter()
        page.get_by_role("link", name=words["gu"]["checklist.open"]).first.click()
        page.wait_for_url("**/checklist/ration-card")
        page.locator("label[for='item-residence']").click()  # "Proof of residence" (official list)
        page.wait_for_timeout(400)
        shoot(page, out / "07-checklist-gu.png")
        step("document checklist", t0)

        # 5. Ask: one chip per language, then a question that must be refused.
        page.goto(BASE_URL + "/ask", wait_until="networkidle")
        for number, (lang, key) in enumerate(STORY_QUESTIONS, start=1):
            t0 = time.perf_counter()
            if lang != "gu":
                switch_language(page, lang)
            page.get_by_role("button", name=words[lang][key], exact=True).click()
            wait_for_answer(page, 2 * number)
            reply = answers[-1] if answers else {}
            shoot(page, out / f"{7 + number:02d}-ask-{lang}.png")
            step(f"ask ({lang})", t0, provider=reply.get("provider"), fallback_used=reply.get("fallback_used"),
                 found=reply.get("found"), sources=reply.get("sources"))

        t0 = time.perf_counter()
        page.fill("#ask-input", REFUSED_QUESTION)
        page.keyboard.press("Enter")
        wait_for_answer(page, 8)
        reply = answers[-1] if answers else {}
        shoot(page, out / "11-ask-refused-en.png")
        step("ask (refused)", t0, provider=reply.get("provider"), found=reply.get("found"))

        # 6. Reset demo (footer, demo profile only) -> back to the language picker.
        t0 = time.perf_counter()
        page.get_by_role("button", name=words["en"]["footer.resetDemo"]).click()
        page.get_by_role("dialog").wait_for(timeout=20_000)
        shoot(page, out / "12-after-reset.png")
        step("reset demo", t0)

        # Desktop view of the home page for the jury screen.
        desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        desk = desktop.new_page()
        desk.add_init_script("try { localStorage.setItem('preferred-language', 'gu'); } catch (e) {}")
        desk.goto(BASE_URL + "/", wait_until="networkidle")
        desk.wait_for_timeout(400)
        desk.screenshot(path=str(out / "00-home-gu-1440.png"))
        desktop.close()
        browser.close()

    total = round(time.perf_counter() - started, 1)
    report = {
        "label": label,
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "base_url": BASE_URL,
        "machine_seconds_total": total,
        "steps": steps,
    }
    (out / "rehearsal.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total machine time: {total} s -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
