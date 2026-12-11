"""Screenshot and layout audit of the citizen UI (headless Playwright, sync API).

Usage, from the repo root, with the frontend running on http://127.0.0.1:3000:
    backend/.venv/Scripts/python backend/scripts/verify_ui.py [out_dir] [--quick]

For every route x language x width it:
  - sets the language in localStorage before the page loads (so the picker stays closed),
  - checks there is no horizontal overflow (scrollWidth <= innerWidth),
  - checks the demo banner is present and says no money is charged,
  - checks there is exactly one <header> and one <main>,
  - lists visible tap targets smaller than 48px,
  - checks the fixed mobile action bar does not cover the last content block,
  - saves a viewport screenshot.
It also screenshots the first-visit language picker and the landing page at A++.
Exit code 1 if any check fails. A JSON report is written next to the screenshots.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:3000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(BACKEND_DIR / ".playwright-browsers"))

LANGS = ["en", "hi", "gu"]
ALL_WIDTHS = [360, 390, 768, 1440]
KEY_WIDTHS = [390, 1440]
HEIGHTS = {360: 780, 390: 844, 768: 1024, 1440: 900}

# "No money is charged" in each language (from frontend/lib/i18n/*.ts, demo.bannerShort).
NO_MONEY = {"en": "No money", "hi": "कोई पैसा नहीं", "gu": "કોઈ પૈસા"}

# Specimen application so the fee summary and acknowledgement have something to show.
APPLICATION = {
    "serviceId": "ration-card",
    "fields": {"fullName": "SPECIMEN PATEL", "familyMembers": "4"},
    "step": 4,
    "paymentStatus": "paid",
    "workerStatus": "complete",
    "refId": "DEMO-2026-0000",
}

ROUTES: list[tuple[str, str, list[int]]] = [
    ("landing", "/", ALL_WIDTHS),
    ("service", "/services/ration-card", KEY_WIDTHS),
    ("fee", "/services/ration-card/payment", KEY_WIDTHS),
    ("ack", "/services/ration-card/receipt", KEY_WIDTHS),
    ("upload", "/upload", KEY_WIDTHS),
    ("ask", "/ask", KEY_WIDTHS),
    ("verify", "/verify", KEY_WIDTHS),
    ("login", "/login", KEY_WIDTHS),
    ("checklist", "/checklist/ration-card", KEY_WIDTHS),
    # Round 2 pages; they show "coming soon" in round 1.
    ("impact", "/impact", KEY_WIDTHS),
    ("eligibility", "/eligibility", KEY_WIDTHS),
    ("track", "/track", KEY_WIDTHS),
]

AUDIT_JS = r"""
(noMoney) => {
  const visible = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none"; };
  const banner = [...document.querySelectorAll('[role="note"]')].find(el => visible(el) && el.textContent.includes(noMoney));
  const small = [];
  document.querySelectorAll("a[href], button, input, select, [role=button], [role=radio]").forEach(el => {
    if (!visible(el) || el.closest("[inert]") || el.closest(".sr-only") || el.type === "hidden" || el.type === "file") return;
    // Inline text links inside a sentence are exempt (WCAG 2.5.8 inline exception).
    if (el.tagName === "A" && getComputedStyle(el).display === "inline") return;
    const r = el.getBoundingClientRect();
    if (r.height < 47.5 || r.width < 47.5) small.push({ el: el.tagName.toLowerCase(), text: (el.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) });
  });
  // Fixed bottom bar must not cover content: compare the bar top with the bottom of the page content when scrolled to the end.
  let covered = null;
  const bar = [...document.querySelectorAll("div")].find(el => getComputedStyle(el).position === "fixed" && getComputedStyle(el).bottom === "0px" && visible(el));
  if (bar) {
    window.scrollTo(0, document.documentElement.scrollHeight);
    const footer = document.querySelector("footer");
    const barTop = bar.getBoundingClientRect().top;
    const last = footer ? footer.getBoundingClientRect().bottom : document.querySelector("main").getBoundingClientRect().bottom;
    if (last > barTop + 1) covered = { lastContentBottom: Math.round(last), barTop: Math.round(barTop) };
    window.scrollTo(0, 0);
  }
  return {
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    headers: document.querySelectorAll("header").length,
    mains: document.querySelectorAll("main").length,
    banner: Boolean(banner),
    htmlLang: document.documentElement.lang,
    smallTargets: small,
    covered,
  };
}
"""


def _prepare(page: Page, lang: str | None, size: str | None = None) -> None:
    script = "try { sessionStorage.setItem('enigmadoc.application', %s);" % json.dumps(json.dumps(APPLICATION))
    if lang:
        script += f" localStorage.setItem('preferred-language', '{lang}');"
    else:
        script += " localStorage.removeItem('preferred-language');"
    if size:
        script += f" localStorage.setItem('text-size', '{size}');"
    script += " } catch (e) {}"
    page.add_init_script(script)


def _settle(page: Page) -> None:
    page.wait_for_load_state("networkidle", timeout=20_000)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(450)  # let the 150-250ms entry motion finish


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    out = Path(args[0]).resolve() if args else ROOT / "docs" / "screenshots" / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    report: list[dict[str, object]] = []
    failures: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"])

        for name, path, widths in ROUTES:
            for lang in LANGS:
                for width in widths if not quick else [390]:
                    context = browser.new_context(viewport={"width": width, "height": HEIGHTS[width]}, device_scale_factor=1)
                    page = context.new_page()
                    _prepare(page, lang)
                    page.goto(BASE_URL + path, wait_until="domcontentloaded", timeout=30_000)
                    _settle(page)
                    result = page.evaluate(AUDIT_JS, NO_MONEY[lang])
                    label = f"{name}-{lang}-{width}"
                    page.screenshot(path=str(out / f"{label}.png"))
                    context.close()

                    problems = []
                    if result["scrollWidth"] > result["innerWidth"]:
                        problems.append(f"horizontal overflow {result['scrollWidth']}>{result['innerWidth']}")
                    if not result["banner"]:
                        problems.append("demo banner missing")
                    if result["headers"] != 1:
                        problems.append(f"{result['headers']} <header> elements")
                    if result["mains"] != 1:
                        problems.append(f"{result['mains']} <main> elements")
                    if result["htmlLang"] != lang:
                        problems.append(f"html lang={result['htmlLang']}")
                    if result["covered"]:
                        problems.append(f"bottom bar covers content {result['covered']}")
                    if result["smallTargets"]:
                        problems.append(f"{len(result['smallTargets'])} tap targets < 48px")
                    report.append({"label": label, **result, "problems": problems})
                    print(f"{label:28s} {'OK' if not problems else '; '.join(problems)}")
                    failures += [f"{label}: {p}" for p in problems]

        # First visit: full-screen language picker, and the header at A++ on the smallest phone.
        extras = [("picker-390", 390, None, None), ("picker-1440", 1440, None, None)]
        extras += [(f"landing-{lang}-360-a++", 360, lang, "2") for lang in LANGS]
        for label, width, lang, size in extras:
            context = browser.new_context(viewport={"width": width, "height": HEIGHTS[width]}, device_scale_factor=1)
            page = context.new_page()
            _prepare(page, lang, size)
            page.goto(BASE_URL + "/", wait_until="domcontentloaded", timeout=30_000)
            _settle(page)
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            header_clip = page.evaluate(
                "(() => { const h = document.querySelector('header'); return h ? h.scrollWidth > h.clientWidth : false; })()"
            )
            page.screenshot(path=str(out / f"{label}.png"))
            context.close()
            problems = (["horizontal overflow"] if overflow else []) + (["header clipped"] if header_clip else [])
            report.append({"label": label, "problems": problems})
            print(f"{label:28s} {'OK' if not problems else '; '.join(problems)}")
            failures += [f"{label}: {p}" for p in problems]

        browser.close()

    (out / "verify_ui_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if failures:
        print(f"\nVERIFY FAILED ({len(failures)} problems)")
        return 1
    print("\nVERIFY OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
