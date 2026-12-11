"""OCR evaluation on 50 synthetic SPECIMEN identity cards (English, Hindi, Gujarati).

The cards are clearly fake: a "SPECIMEN" badge and watermark, a "not a real document"
footer, no emblem or authority name, names that start with "Specimen" and ID numbers that
start with 0000 (real Aadhaar numbers never do). Never real IDs.

How the cards are made:
- The card layout is drawn as HTML in headless Chromium on the running frontend, so the
  Hindi and Gujarati labels use the app's own Mukta fonts with correct shaping (Pillow in
  this venv has no complex-script shaping and the repo ships no Indic TTF).
- Pillow then makes the hard cases: rotated (3-8 degrees), blurred (Gaussian radius
  1.5-2.5) and dark (brightness 0.35-0.5). Seeded, so every run makes the same 50 cards.
- Cards and their truth go to .tmp/ocr_eval/ (git-ignored).

What is measured, per provider, after the app's own preprocessing (deskew + CLAHE) and
structuring step (no LLM: rules for Tesseract, Gemini's own fields for Gemini vision):
field accuracy for name, date of birth, gender and the last 4 ID digits; cards with all 4
right; wrong values that were NOT flagged for review (silent errors); time per card.

Providers:
- tesseract: as configured (TESSERACT_LANGS, default eng+hin+guj), and an `eng` only run,
  because the Hindi and Gujarati language data may not be installed;
- app chain via backend: --max-gemini cards (default 4: the phase budget is about 20 real
  calls in total) are sent to the running backend's POST /api/ocr/extract, so the real chain
  (Gemini vision first in the demo profile) runs with the backend's own keys; the provider
  that read each card is recorded. This script never loads backend/.env itself.
The demo fixture is not evaluated: it always returns the same sample.

Run from the repo root with the frontend on http://127.0.0.1:3000:
    backend/.venv/Scripts/python -I backend/eval/run_ocr_eval.py
Results: backend/eval/results/<date>-ocr.json and <date>-ocr.md.
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import random
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

WORK_DIR = REPO_DIR / ".tmp" / "ocr_eval"
RESULTS_DIR = BACKEND_DIR / "eval" / "results"
BASE_URL = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:3000")
BACKEND_URL = "http://127.0.0.1:8000"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(BACKEND_DIR / ".playwright-browsers"))

FIELDS = ("name", "dob", "gender", "id_last4")
CONDITIONS = ("clean", "rotated", "blurred", "dark")
LANGS = ("en", "hi", "gu")

FIRST = ("Asha", "Ravi", "Meena", "Kiran", "Nilesh", "Pooja", "Arjun", "Hetal", "Vikram", "Sneha", "Farah", "Joseph")
LAST = ("Patel", "Shah", "Desai", "Mehta", "Joshi", "Parmar", "Trivedi", "Rana", "Khan", "Dsouza")
FEMALE = {"Asha", "Meena", "Pooja", "Hetal", "Sneha", "Farah"}

# Hindi and Gujarati card labels: TODO native review
LABELS: dict[str, dict[str, str]] = {
    "en": {"title": "SAMPLE IDENTITY CARD", "dob": "DOB", "M": "Male", "F": "Female",
           "footer": "SPECIMEN · NOT A REAL DOCUMENT · EnigmaDoc evaluation", "font": "sans-serif"},
    "hi": {"title": "नमूना पहचान पत्र", "dob": "जन्म तिथि / DOB", "M": "पुरुष / Male", "F": "महिला / Female",
           "footer": "SPECIMEN · असली दस्तावेज़ नहीं · EnigmaDoc evaluation", "font": "var(--font-devanagari),sans-serif"},
    "gu": {"title": "નમૂના ઓળખ કાર્ડ", "dob": "જન્મ તારીખ / DOB", "M": "પુરુષ / Male", "F": "સ્ત્રી / Female",
           "footer": "SPECIMEN · સાચો દસ્તાવેજ નથી · EnigmaDoc evaluation", "font": "var(--font-gujarati),sans-serif"},
}


@dataclass
class Card:
    id: str
    lang: str
    condition: str
    name: str
    dob: str  # YYYY-MM-DD
    gender: str  # M / F
    id_number: str
    id_last4: str
    degrade: float  # angle, blur radius or brightness factor (0 for clean)


def make_cards(count: int, seed: int) -> list[Card]:
    rng = random.Random(seed)
    cards: list[Card] = []
    for index in range(count):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        year, month, day = rng.randint(1950, 2006), rng.randint(1, 12), rng.randint(1, 28)
        lang = LANGS[index % 3]
        # 12 clean cards, then rotated / blurred / dark in turns of 3 (one per language).
        condition = "clean" if index < 12 else CONDITIONS[1 + ((index - 12) // 3) % 3]
        degrade = {
            "clean": 0.0,
            "rotated": round(rng.choice((-1, 1)) * rng.uniform(3, 8), 1),
            "blurred": round(rng.uniform(1.5, 2.5), 2),
            "dark": round(rng.uniform(0.35, 0.5), 2),
        }[condition]
        middle, tail = f"{rng.randint(0, 9999):04d}", f"{rng.randint(0, 9999):04d}"
        cards.append(Card(
            id=f"card-{index + 1:02d}", lang=lang, condition=condition, name=f"Specimen {first} {last}",
            dob=f"{year:04d}-{month:02d}-{day:02d}", gender="F" if first in FEMALE else "M",
            id_number=f"0000 {middle} {tail}", id_last4=tail, degrade=degrade,
        ))
    return cards


def card_html(card: Card) -> str:
    label = LABELS[card.lang]
    year, month, day = card.dob.split("-")
    return f"""
<div id="eval-card" style="position:fixed;left:0;top:0;z-index:2147483647;width:860px;padding:28px;background:#ece9e2;">
  <div style="position:relative;overflow:hidden;width:804px;height:470px;border-radius:22px;background:#ffffff;
              border:2px solid #b9b3a6;font-family:{label['font']};color:#1b2333;">
    <div style="display:flex;justify-content:space-between;align-items:center;padding:18px 28px;background:#e6efee;border-bottom:2px solid #b9b3a6;">
      <div style="font-size:30px;font-weight:800;line-height:1.2;">{label['title']}</div>
      <div style="font-size:20px;font-weight:800;border:3px solid #9a2b1f;color:#9a2b1f;padding:6px 14px;border-radius:10px;font-family:sans-serif;">SPECIMEN</div>
    </div>
    <div style="display:flex;gap:30px;padding:26px 28px;">
      <svg width="140" height="170" viewBox="0 0 150 180" aria-hidden="true">
        <rect x="1" y="1" width="148" height="178" rx="12" fill="#f1efe9" stroke="#b9b3a6" stroke-width="2"/>
        <circle cx="75" cy="68" r="32" fill="#c9c3b6"/><path d="M22 168c6-38 28-56 53-56s47 18 53 56z" fill="#c9c3b6"/>
      </svg>
      <div style="display:flex;flex-direction:column;gap:6px;font-size:27px;line-height:1.35;">
        <div style="font-weight:700;">{card.name}</div>
        <div>{label['dob']}: {day}/{month}/{year}</div>
        <div>{label[card.gender]}</div>
        <div style="margin-top:10px;font-size:34px;font-weight:800;letter-spacing:.08em;">{card.id_number}</div>
      </div>
    </div>
    <div style="position:absolute;left:0;right:0;bottom:0;padding:12px 28px;background:#9a2b1f;color:#ffffff;font-size:19px;font-weight:700;">
      {label['footer']}
    </div>
    <div style="position:absolute;left:200px;top:190px;transform:rotate(-18deg);font-size:110px;font-weight:800;
                color:rgba(154,43,31,.08);letter-spacing:.06em;font-family:sans-serif;">SPECIMEN</div>
  </div>
</div>"""


def render_cards(cards: list[Card]) -> None:
    from PIL import Image, ImageEnhance, ImageFilter
    from playwright.sync_api import sync_playwright

    out_dir = WORK_DIR / "cards"
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-gpu", "--no-sandbox"])
        page = browser.new_context(viewport={"width": 1000, "height": 700}, device_scale_factor=1.0).new_page()
        page.goto(BASE_URL + "/", wait_until="networkidle", timeout=30_000)
        for card in cards:
            page.evaluate("document.getElementById('eval-card')?.remove()")
            page.evaluate("(html) => document.body.insertAdjacentHTML('beforeend', html)", card_html(card))
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(120)
            raw = page.locator("#eval-card").screenshot()
            image = Image.open(io.BytesIO(raw)).convert("RGB")
            if card.condition == "rotated":
                image = image.rotate(card.degrade, expand=True, fillcolor=(236, 233, 226), resample=Image.BICUBIC)
            elif card.condition == "blurred":
                image = image.filter(ImageFilter.GaussianBlur(card.degrade))
            elif card.condition == "dark":
                image = ImageEnhance.Contrast(ImageEnhance.Brightness(image).enhance(card.degrade)).enhance(0.8)
            image.save(out_dir / f"{card.id}.png")
        browser.close()
    (WORK_DIR / "truth.json").write_text(json.dumps([asdict(c) for c in cards], indent=2), encoding="utf-8")


def preprocess(path: Path) -> bytes:
    from app.services.ocr_engine import _preprocess  # the app's own deskew + CLAHE

    return _preprocess(io.BytesIO(path.read_bytes()))


def normalise_name(value: str | None) -> str:
    return " ".join((value or "").split()).casefold()


async def read_card(provider: Any, card: Card) -> dict[str, Any]:
    from app.services.structuring import structure_document

    png = preprocess(WORK_DIR / "cards" / f"{card.id}.png")
    started = time.perf_counter()
    try:
        ocr = await asyncio.wait_for(provider.extract(png), timeout=60)
    except Exception as exc:  # noqa: BLE001 - a failed read is a result, not a crash
        return {"card": card.id, "error": type(exc).__name__, "ms": round((time.perf_counter() - started) * 1000, 1)}
    elapsed = round((time.perf_counter() - started) * 1000, 1)
    doc = await structure_document(ocr, use_llm=False)
    got = {"name": doc.name, "dob": doc.dob, "gender": doc.gender}
    fields: dict[str, dict[str, Any]] = {}
    for key, extracted in got.items():
        truth = getattr(card, key)
        value = extracted.value
        correct = normalise_name(value) == normalise_name(truth) if key == "name" else (value or "").upper() == truth.upper()
        fields[key] = {"value": value, "correct": correct, "flagged": extracted.needs_review, "missing": value is None}
    fields["id_last4"] = {
        "value": doc.id_last4, "correct": doc.id_last4 == card.id_last4,
        "flagged": doc.id_masked.needs_review, "missing": doc.id_last4 is None,
    }
    return {"card": card.id, "ms": elapsed, "lines": len(ocr.lines), "fields": fields}


def summarise(rows: list[dict[str, Any]], cards: dict[str, Card]) -> dict[str, Any]:
    def block(selected: list[dict[str, Any]]) -> dict[str, Any]:
        read = [r for r in selected if "fields" in r]
        out: dict[str, Any] = {"cards": len(selected), "read": len(read), "errors": len(selected) - len(read)}
        for key in FIELDS:
            out[key] = (sum(1 for r in read if r["fields"][key]["correct"]) / len(selected)) if selected else None
        out["all_fields"] = (sum(1 for r in read if all(r["fields"][k]["correct"] for k in FIELDS)) / len(selected)) if selected else None
        wrong = [r["fields"][k] for r in read for k in FIELDS if not r["fields"][k]["correct"] and not r["fields"][k]["missing"]]
        out["wrong_values"] = len(wrong)
        out["wrong_not_flagged"] = sum(1 for f in wrong if not f["flagged"])
        times = [r["ms"] for r in read]
        out["ms_median"] = statistics.median(times) if times else None
        return out

    summary: dict[str, Any] = {"all": block(rows)}
    for lang in LANGS:
        summary[f"lang:{lang}"] = block([r for r in rows if cards[r["card"]].lang == lang])
    for condition in CONDITIONS:
        summary[f"condition:{condition}"] = block([r for r in rows if cards[r["card"]].condition == condition])
    return summary


async def evaluate(cards: list[Card], max_gemini: int) -> dict[str, Any]:
    from app.core.config import get_settings
    from app.services.ocr.providers import TesseractProvider

    by_id = {card.id: card for card in cards}
    runs: dict[str, Any] = {}
    settings = get_settings()

    try:
        configured = TesseractProvider()
        variants = [(f"tesseract ({settings.tesseract_langs} requested)", configured)]
        if settings.tesseract_langs != "eng":
            eng_only = TesseractProvider()
            eng_only._langs = "eng"  # noqa: SLF001 - evaluation variant
            variants.append(("tesseract (eng only)", eng_only))
        for label, provider in variants:
            rows = [await read_card(provider, card) for card in cards]
            runs[label] = {"n": len(rows), "summary": summarise(rows, by_id), "rows": rows}
            print(f"{label}: {runs[label]['summary']['all']}")
    except Exception as exc:  # noqa: BLE001
        runs["tesseract"] = {"skipped": type(exc).__name__}

    if max_gemini > 0:
        # One card per language and condition first, so a small subset still covers them.
        picked: list[Card] = []
        for card in sorted(cards, key=lambda c: (c.condition == "clean", c.id)):
            if len(picked) >= max_gemini:
                break
            if not any(p.lang == card.lang or p.condition == card.condition for p in picked):
                picked.append(card)
        for card in cards:
            if len(picked) >= max_gemini:
                break
            if card not in picked:
                picked.append(card)
        rows = await read_cards_via_backend(picked)
        label = "app chain via backend"
        runs[label] = {"n": len(rows), "summary": summarise(rows, by_id), "rows": rows,
                       "providers": sorted({str(r.get("provider")) for r in rows if "fields" in r})}
        print(f"{label}: {runs[label]['summary']['all']} providers {runs[label]['providers']}")
    return runs


async def read_cards_via_backend(picked: list[Card]) -> list[dict[str, Any]]:
    """POST /api/ocr/extract on the running backend: the real chain (Gemini vision first in the
    demo profile) with the backend's own keys. Real API calls: keep the list short."""
    import httpx

    rows: list[dict[str, Any]] = []
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=120.0) as client:
        for index, card in enumerate(picked):
            if index:
                await asyncio.sleep(5)
            data = (WORK_DIR / "cards" / f"{card.id}.png").read_bytes()
            started = time.perf_counter()
            try:
                response = await client.post("/api/ocr/extract", files={"file": (f"{card.id}.png", data, "image/png")})
            except httpx.HTTPError as exc:
                rows.append({"card": card.id, "error": type(exc).__name__, "ms": 0.0})
                continue
            elapsed = round((time.perf_counter() - started) * 1000, 1)
            if response.status_code != 200:
                rows.append({"card": card.id, "error": f"HTTP {response.status_code}", "ms": elapsed})
                continue
            body = response.json()
            fields: dict[str, dict[str, Any]] = {}
            for key in ("name", "dob", "gender"):
                value = body[key]["value"]
                truth = getattr(card, key)
                correct = normalise_name(value) == normalise_name(truth) if key == "name" else (value or "").upper() == truth.upper()
                fields[key] = {"value": value, "correct": correct, "missing": value is None,
                               "flagged": value is None or float(body[key]["confidence"]) < 0.75}
            masked = body["id_number"]["value"]
            last4 = masked[-4:] if masked else None
            fields["id_last4"] = {"value": last4, "correct": last4 == card.id_last4, "missing": last4 is None,
                                  "flagged": last4 is None or float(body["id_number"]["confidence"]) < 0.75}
            if body.get("is_demo"):
                # The demo fixture answered: the app labels the whole result as a sample, so
                # none of these values is shown as if it were read from the photo.
                for field in fields.values():
                    field["flagged"] = True
            rows.append({"card": card.id, "ms": elapsed, "provider": body.get("ocr_provider"),
                         "method": body.get("extraction_method"), "is_demo": body.get("is_demo"), "fields": fields})
            print(f"  backend {card.id} ({card.lang}, {card.condition}): provider {body.get('ocr_provider')}, {elapsed:.0f} ms")
    return rows


def pct(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.0f}%"


def markdown(report: dict[str, Any]) -> str:
    meta = report["meta"]
    lines = [
        f"# OCR evaluation, {meta['date']}",
        "",
        f"Run at {meta['run_at']} on commit `{meta['commit']}`. {meta['n_cards']} synthetic SPECIMEN cards "
        f"(seed {meta['seed']}): {meta['per_language']} by language, {meta['per_condition']} by condition. "
        "Fields: name, date of birth, gender, last 4 ID digits. Each card goes through the app's preprocessing "
        "(deskew + contrast) and structuring rules; no LLM is used for structuring.",
        "",
        "These cards are clean renders with simple distortions, not phone photos of real documents, so the "
        "numbers show relative strengths, not field accuracy in the wild. Hindi and Gujarati card labels: TODO native review.",
        "",
        f"Tesseract language data installed on this machine: {', '.join(meta['tesseract_installed_langs']) or 'none found'}. "
        "When `hin`/`guj` are missing, Tesseract loads only the languages it has, so the configured run reads "
        "Latin text only (names, dates and ID digits are printed in Latin script on these cards).",
        "",
        "| Provider | Slice | Cards | Read | Name | DOB | Gender | ID last 4 | All 4 right | Wrong values not flagged | Median time |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for provider, run in report["runs"].items():
        if "skipped" in run:
            lines.append(f"| {provider} | skipped: {run['skipped']} | | | | | | | | | |")
            continue
        for slice_name, s in run["summary"].items():
            if not s["cards"]:
                continue
            median = "-" if s["ms_median"] is None else f"{s['ms_median']:.0f} ms"
            lines.append(
                f"| {provider} | {slice_name} | {s['cards']} | {s['read']} | {pct(s['name'])} | {pct(s['dob'])} | "
                f"{pct(s['gender'])} | {pct(s['id_last4'])} | {pct(s['all_fields'])} | {s['wrong_not_flagged']} of {s['wrong_values']} | {median} |"
            )
    lines += ["", "A card that could not be read counts as wrong on every field. \"Wrong values not flagged\" are "
              "wrong values shown without the \"please check\" marker (confidence at or above 0.75); a result from "
              "the demo fixture counts as flagged, because the app labels it as a sample."]
    before = RESULTS_DIR / f"{meta['date']}-ocr-before-deskew-fix.md"
    if before.exists():
        lines += ["", f"The first run that day (`{before.name}`) used the old deskew step, which turned tilted cards "
                  "the wrong way; it also holds the 4 cards sent to the running backend (Gemini vision did not "
                  "answer, so Tesseract and once the labelled demo fixture read them). This run is after the fix, "
                  "Tesseract only, with no API calls."]
    backend_run = report["runs"].get("app chain via backend")
    if backend_run and "rows" in backend_run:
        lines += ["", "Cards sent to the running backend (POST /api/ocr/extract):", ""]
        for row in backend_run["rows"]:
            lines.append(f"- {row['card']}: provider `{row.get('provider', row.get('error'))}`"
                         + (" (demo fixture: sample shown, labelled)" if row.get("is_demo") else ""))
    return "\n".join(lines) + "\n"


def rescore(date: str) -> int:
    """Apply the current scoring rules to the raw rows of a saved run (same reads, no new calls)."""
    path = RESULTS_DIR / f"{date}-ocr.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    meta = report["meta"]
    by_id = {card.id: card for card in make_cards(meta["n_cards"], meta["seed"])}
    meta.setdefault("tesseract_installed_langs", tesseract_langs_installed())
    for run in report["runs"].values():
        if "rows" not in run:
            continue
        for row in run["rows"]:
            if row.get("is_demo") and "fields" in row:
                for field in row["fields"].values():
                    field["flagged"] = True
        run["summary"] = summarise(run["rows"], by_id)
    meta["rescored_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (RESULTS_DIR / f"{date}-ocr.md").write_text(markdown(report), encoding="utf-8")
    print(f"rescored {path.relative_to(REPO_DIR)}")
    return 0


def tesseract_langs_installed() -> list[str]:
    try:
        out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [line.strip() for line in out.splitlines()[1:] if line.strip()]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_DIR, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-gemini", type=int, default=4)
    parser.add_argument("--skip-render", action="store_true", help="reuse the cards in .tmp/ocr_eval/cards")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--rescore", action="store_true",
                        help="recompute summaries and the table from the saved <date>-ocr.json rows (no OCR, no API calls)")
    args = parser.parse_args()

    if args.rescore:
        return rescore(args.date)
    cards = make_cards(args.count, args.seed)
    if not args.skip_render:
        render_cards(cards)
    runs = asyncio.run(evaluate(cards, args.max_gemini))
    report = {
        "meta": {
            "date": args.date,
            "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": git_commit(),
            "n_cards": len(cards),
            "seed": args.seed,
            "per_language": {lang: sum(1 for c in cards if c.lang == lang) for lang in LANGS},
            "per_condition": {cond: sum(1 for c in cards if c.condition == cond) for cond in CONDITIONS},
            "tesseract_installed_langs": tesseract_langs_installed(),
        },
        "runs": runs,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_json = RESULTS_DIR / f"{args.date}-ocr.json"
    out_md = RESULTS_DIR / f"{args.date}-ocr.md"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(markdown(report), encoding="utf-8")
    print(f"wrote {out_json.relative_to(REPO_DIR)} and {out_md.relative_to(REPO_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
