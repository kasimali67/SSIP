"""Render the SPECIMEN demo document (a clearly fake bilingual identity card) to PNG.

Usage, from the repo root, with the frontend running on http://127.0.0.1:3000:
    backend/.venv/Scripts/python backend/scripts/make_specimen_card.py

The card is drawn as HTML in headless Chromium so it uses the app's own self-hosted
Mukta / Mukta Vaani fonts (Gujarati and Latin). It imitates no real document: no emblem,
no authority name, a "SPECIMEN" watermark and a "not a real document" footer. The person
is the same specimen persona as the sandbox records ("Specimen Kumar Patel", ID ending 4321).

Writes:
    docs/demo/specimen-card.png             (for the demo script and the README)
    frontend/public/demo/specimen-card.png  ("Try with a sample document" in the app)
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:3000")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

OUTPUTS = [ROOT / "docs" / "demo" / "specimen-card.png", ROOT / "frontend" / "public" / "demo" / "specimen-card.png"]

# Gujarati lines: TODO native review
CARD_HTML = """
<div id="specimen-card" style="position:fixed;left:0;top:0;z-index:2147483647;width:860px;padding:28px;background:#e9e6df;">
  <div style="position:relative;overflow:hidden;width:804px;height:500px;border-radius:22px;background:#ffffff;
              border:2px solid #b9b3a6;font-family:var(--font-gujarati),sans-serif;color:#1b2333;">
    <div style="display:flex;justify-content:space-between;align-items:center;padding:18px 28px;background:#dfeceb;border-bottom:2px solid #b9b3a6;">
      <div>
        <div style="font-size:30px;font-weight:800;line-height:1.2;">નમૂના ઓળખ કાર્ડ</div>
        <div style="font-size:22px;font-weight:700;letter-spacing:.02em;">SAMPLE IDENTITY CARD (DEMO)</div>
      </div>
      <div style="font-size:20px;font-weight:800;border:3px solid #9a2b1f;color:#9a2b1f;padding:6px 14px;border-radius:10px;">SPECIMEN</div>
    </div>
    <div style="display:flex;gap:30px;padding:26px 28px;">
      <svg width="150" height="180" viewBox="0 0 150 180" aria-hidden="true">
        <rect x="1" y="1" width="148" height="178" rx="12" fill="#f1efe9" stroke="#b9b3a6" stroke-width="2"/>
        <circle cx="75" cy="68" r="32" fill="#c9c3b6"/>
        <path d="M22 168c6-38 28-56 53-56s47 18 53 56z" fill="#c9c3b6"/>
      </svg>
      <div style="display:flex;flex-direction:column;gap:6px;font-size:27px;line-height:1.35;">
        <div style="font-weight:700;">નમૂનો કુમાર પટેલ</div>
        <div style="font-weight:700;">Specimen Kumar Patel</div>
        <div>જન્મ તારીખ / DOB: 15/08/1990</div>
        <div>પુરુષ / Male</div>
        <div style="margin-top:10px;font-size:34px;font-weight:800;letter-spacing:.08em;">0000 0000 4321</div>
      </div>
    </div>
    <div style="position:absolute;left:0;right:0;bottom:0;padding:12px 28px;background:#9a2b1f;color:#ffffff;font-size:19px;font-weight:700;">
      SPECIMEN · NOT A REAL DOCUMENT · નમૂનો, સાચો દસ્તાવેજ નથી · EnigmaDoc demo
    </div>
    <div style="position:absolute;left:180px;top:190px;transform:rotate(-18deg);font-size:110px;font-weight:800;
                color:rgba(154,43,31,.10);letter-spacing:.06em;pointer-events:none;">SPECIMEN</div>
  </div>
</div>
"""


def main() -> int:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        context = browser.new_context(viewport={"width": 1000, "height": 700}, device_scale_factor=1.5)
        page = context.new_page()
        page.add_init_script("try { localStorage.setItem('preferred-language', 'gu'); } catch (e) {}")
        page.goto(BASE_URL + "/", wait_until="networkidle", timeout=30_000)
        page.evaluate("(html) => document.body.insertAdjacentHTML('beforeend', html)", CARD_HTML)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        OUTPUTS[0].parent.mkdir(parents=True, exist_ok=True)
        page.locator("#specimen-card").screenshot(path=str(OUTPUTS[0]))
        browser.close()
    for extra in OUTPUTS[1:]:
        extra.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUTPUTS[0], extra)
    print("\n".join(str(path.relative_to(ROOT)) for path in OUTPUTS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
