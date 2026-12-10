"""Render the installable-app icons from the EnigmaDoc brand mark (document with a check
mark on a teal tile, as in components/shell/Wordmark.tsx). No emblem, no logo of anyone else.

Usage, from the repo root (no server needed):
    backend/.venv/Scripts/python backend/scripts/make_pwa_icons.py

Writes frontend/public/icons/: icon.svg, icon-192.png, icon-512.png, icon-maskable-512.png
(mark inside the 80% safe zone on a full-bleed tile) and apple-touch-icon.png (180).
"""
from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "icons"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "backend" / ".playwright-browsers"))

PRIMARY = "#0F5F5C"
ACCENT = "#E3A21A"


def icon_svg(size: int, *, maskable: bool) -> str:
    """Teal tile, white document, marigold check. Maskable: full-bleed tile, smaller mark."""
    radius = 0 if maskable else round(size * 0.22)
    scale = 0.5 if maskable else 0.62
    mark = size * scale
    offset = (size - mark) / 2
    stroke = 1.9
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">
  <rect width="{size}" height="{size}" rx="{radius}" fill="{PRIMARY}"/>
  <g transform="translate({offset:.2f} {offset:.2f}) scale({mark / 24:.4f})" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" stroke="#fff" stroke-width="{stroke}"/>
    <path d="M14 3v5h5" stroke="#fff" stroke-width="{stroke}"/>
    <path d="m9 14 2 2 4-4" stroke="{ACCENT}" stroke-width="{stroke + 0.4}"/>
  </g>
</svg>"""


TARGETS = [
    ("icon-192.png", 192, False),
    ("icon-512.png", 512, False),
    ("icon-maskable-512.png", 512, True),
    ("apple-touch-icon.png", 180, True),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "icon.svg").write_text(icon_svg(512, maskable=False), encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        page = browser.new_page(viewport={"width": 600, "height": 600})
        for name, size, maskable in TARGETS:
            page.set_content(
                f'<html><body style="margin:0;background:transparent">{icon_svg(size, maskable=maskable)}</body></html>'
            )
            page.locator("svg").screenshot(path=str(OUT / name), omit_background=True)
        browser.close()
    print("\n".join(str((OUT / name).relative_to(ROOT)) for name in ["icon.svg", *[t[0] for t in TARGETS]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
