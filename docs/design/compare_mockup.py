"""Compose mockup vs built screenshots side by side (docs/screenshots/phase1/compare-*.png). Run from the repo root after backend/scripts/verify_ui.py."""
from PIL import Image, ImageDraw, ImageFont
import pathlib
M = pathlib.Path("docs/screenshots/mockup"); P = pathlib.Path("docs/screenshots/phase1")
pairs = [
    ("compare-picker-390.png", M / "mockup-A-phone-1-language-390.png", P / "picker-390.png"),
    ("compare-landing-gu-390.png", M / "mockup-A-phone-2-landing-390.png", P / "landing-gu-390.png"),
    ("compare-upload-gu-390.png", M / "mockup-A-phone-3-upload-camera-390.png", P / "upload-gu-390.png"),
    ("compare-desktop-1440.png", M / "mockup-A-desktop-landing-1440.png", P / "landing-en-1440.png"),
]
try:
    font = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = ImageFont.load_default()
for name, left, right in pairs:
    a, b = Image.open(left).convert("RGB"), Image.open(right).convert("RGB")
    if a.width != b.width:  # scale the (2x) mockup down to the build width
        a = a.resize((b.width, round(a.height * b.width / a.width)), Image.LANCZOS)
    h = min(max(a.height, b.height), 1100)
    gap, top = 32, 48
    out = Image.new("RGB", (a.width + b.width + gap * 3, h + top + gap), "#FAF9F6")
    d = ImageDraw.Draw(out)
    d.text((gap, 14), "Approved mockup (direction A)", fill="#0E1726", font=font)
    d.text((gap * 2 + a.width, 14), "Built app, Phase 1", fill="#0E1726", font=font)
    out.paste(a.crop((0, 0, a.width, min(a.height, h))), (gap, top))
    out.paste(b.crop((0, 0, b.width, min(b.height, h))), (gap * 2 + a.width, top))
    out.save(P / name, optimize=True)
    print(name, out.size)
