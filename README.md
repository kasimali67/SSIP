# EnigmaDoc

**Blended RAG + Document Intelligence for Multilingual Government Form Automation**, an SSIP 2.0 proof of concept at KPGU.

EnigmaDoc is designed to help a citizen in Gujarat prepare a government application in Gujarati, Hindi or English, on a low-end Android phone. The citizen takes a photo of an ID card or certificate. The app reads it, checks the details against a sandbox records service, answers questions about the service from official public pages (with a link to the page it used), and prepares a document checklist. It has not yet been tried with real users: every result below comes from the team's own tests.

> **Demo / sandbox.** This is not a government website and no money is charged. Every person, ID number and record in this repository is specimen data. The app never submits anything to a real government portal.

| Gujarati answer from an official page | Reading a SPECIMEN card | Desktop home |
|---|---|---|
| <img src="docs/screenshots/demo/online/08-ask-gu.png" width="240" alt="Gujarati answer with a source link to the official ration-card page"> | <img src="docs/screenshots/demo/online/04-chat-document-read-gu.png" width="240" alt="Fields read from a specimen card, with confidence and a 'please check' warning"> | <img src="docs/screenshots/phase9/round2/landing-en-1440.png" width="420" alt="Desktop home page with a phone showing a Gujarati answer"> |

## What works, what is sandbox, what is planned

### Works (round 1 preset, shown at the first demo)
- **Three languages throughout.** A language picker on the first visit, a language pill that is always visible, and every screen in Gujarati, Hindi or English. A / A+ / A++ text size. Layout checked from 360 px to 1440 px wide.
- **Reading a document photo.** The citizen can use the camera or a file, rotate and crop the photo, and get a check for blurry or dark photos. Name, date of birth, gender and the last 4 ID digits are read, each with a confidence value. Unclear fields are marked "please check". ID numbers are masked to the last 4 digits. Reading order: Gemini vision, then Tesseract (with deskew and contrast clean-up), then a labelled sample result.
- **Answers from official rules.** The AI is told to answer only from 14 official public pages (UIDAI, Income Tax e-Filing, Election Commission, National Scholarship Portal, Collectorate Ahmedabad), split into 387 chunks. Each answer cites and links its pages. When no page is close enough, the app says "could not find this in the official rules" and does not call the AI at all.
  - Search: multilingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2`) combined with a keyword step for service names in all three languages ("blended" retrieval).
  - The AI chain is Gemini, then Groq, then saved real answers. Each answer says which provider produced it, and the UI shows a tag when a backup provider or a saved answer was used.
- **Voice.** Voice input and "Read aloud" use the browser's built-in speech features (Web Speech API), set to the chosen language. EnigmaDoc has no speech-recognition model of its own. Voice input works only in browsers that offer speech recognition, and "Read aloud" only when the device has a voice for that language.
- **Document checklists** for the four services in the app (PAN, ration card, Aadhaar update, voter ID). They are taken item by item from the official pages and can be printed or shared on WhatsApp through a prefilled link; nothing is sent automatically.
- **Offline rehearsal mode.** Saved answers to the demo questions (8 of the 9 question chips; the Hindi fee answer was removed because it mistranslated a category name) and local document reading let the demo run without any AI provider.

### Works (round 2 preset)
- An eligibility helper that asks five questions. It uses typed rules that cite the official page, with no AI.
- "Useful / not useful" answer ratings, stored without question text or user data.
- A one-page SPECIMEN practice PDF of the citizen's details.
- An application tracker kept only on the phone.
- An installable app (PWA) with an offline page.
- Streamed answers.
- An **Impact page** (`/impact`) that shows the dated evaluation results below, read from the result files.

### Sandbox or mock (clearly labelled in the app)
- **Records check**: a DigiLocker sandbox adapter with specimen records. Live DigiLocker access needs government partner registration.
- **Fee summary and acknowledgement**: demo screens. No payment is taken, there are no payment brands and there is no QR code.
- **Form filling**: a Playwright worker can fill a mock portal on `localhost` only, stopping at the human CAPTCHA/OTP step. It has a backend endpoint and tests but is not connected to the citizen screens.

### Built but not yet tried with real accounts
- The **full profile**: Supabase Postgres with pgvector, Sarvam translation and voice, and Supabase login. It is covered by tests with simulated network calls only. Setup steps are in [docs/ROUND2_SETUP.md](docs/ROUND2_SETUP.md).

### Not done yet
- Native-speaker review of the Hindi and Gujarati text. It was written by the developer with AI help and is marked for review.
- Official pages for caste certificates for SEBC and unreserved classes, ration-card renewal and changes, and Gujarat state pension portals. No usable official page was found, so the app says it cannot answer these.
- Hindi and Gujarati language data for Tesseract on the demo laptop.
- Deployment. The app runs on a laptop and is not hosted anywhere.
- Testing with real users or on real low-end phones. So far only the team has used the app.

## Evaluation (run 2026-12-11)

Every figure below comes from a script in [backend/eval/](backend/eval/), saved with its date in [backend/eval/results/](backend/eval/results/). The test sets were built by the team, not collected from real users. The Hindi and Gujarati test questions still need native review.

**Search, a 103-question EN/HI/GU test set built by the team** (37 English, 33 Hindi, 33 Gujarati; 88 answerable, 15 not answerable from the pages). A hit means the right official page was found; the percentages are over the 88 answerable questions. No API calls were made.

| Search | Right page first | Right page in top 5 | MRR |
|---|---|---|---|
| Embeddings only | 72.7% | 84.1% | 0.773 |
| Blended (used by the app) | 81.8% | 89.8% | 0.850 |
| Blended: English / Hindi / Gujarati | 90.6% / 85.7% / 67.9% | 96.9% / 92.9% / 78.6% | 0.930 / 0.893 / 0.717 |

- Search takes a median of 12 ms per question on the laptop.
- Of the 15 unanswerable questions, 4 were stopped before the AI; for the other 11 the AI must decline.
- **Live answers** (18 questions from the same test set, 6 per language; 16 answered by Groq, 2 stopped before the AI): the key fact was in the answer for 13 of 15 answerable questions (English 5/5, Hindi 5/5, Gujarati 3/5). All 3 unanswerable questions were declined. Median answer time was 1,093 ms (90th percentile 1,724 ms). This is a small sample because free-tier API calls are limited.

**Document reading, 50 synthetic SPECIMEN cards made by the team** (Tesseract with the app's clean-up; Tesseract had English language data only, and the name, date and ID digits on these cards are printed in Latin script):
- All four fields were right on 88% of cards: 100% of clear and dark cards, 92.9% of tilted cards and 58.3% of blurred cards.
- The 4 wrong values were all marked "please check".
- The evaluation found a bug in the straightening step, which tilted photos further the wrong way. Before the fix, all four fields were right on 64% of cards.
- These are clean computer images with added distortions, not phone photos, so real-world accuracy will be lower.
- Gemini vision did not answer on the test day (free-tier quota), so there is no Gemini figure.

Full tables: [RAG results](backend/eval/results/2026-12-11.md) · [OCR results](backend/eval/results/2026-12-11-ocr.md) · [OCR before the fix](backend/eval/results/2026-12-11-ocr-before-deskew-fix.md).

## How it is built

| Part | Demo profile (laptop, round 1) | Full profile (round 2) |
|---|---|---|
| Database | SQLite file (`sqlite+aiosqlite`) | Supabase Postgres (`postgresql+asyncpg`), same models |
| Search | Local vector index (numpy cosine) plus the keyword step | pgvector plus the keyword step |
| AI answers | Gemini, then Groq (or another OpenAI-compatible endpoint), then saved answers | Same chain |
| Language | The AI answers directly in the user's language | Sarvam translation, with the direct answer as backup |
| Voice | Browser speech recognition and speech synthesis (no speech model of our own) | Sarvam speech API, with the browser as backup (built, tested only with simulated calls) |
| Document reading | Gemini vision, then Tesseract, then a labelled sample | Google Vision first, then the same chain |
| Records check | DigiLocker sandbox | DigiLocker sandbox |

- `APP_PROFILE=demo|full` picks the implementations.
- `FEATURE_PRESET=round1|round2` picks what the citizen sees. One `FEATURE_<NAME>=true|false` line overrides a single feature.
- Hidden features disappear from navigation, and their pages show "Coming soon".
- `GET /health` reports which implementation of each part is active. It never shows keys.

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Stack:**
- Frontend: Next.js 15 (App Router), React 19, strict TypeScript, Tailwind CSS, shadcn/ui, framer-motion, Mukta / Mukta Vaani fonts.
- Backend: FastAPI, Pydantic v2, async SQLAlchemy 2, Alembic, fastembed.

## Run it

You need Python 3.11+, Node 22.6+ (the rule tests use `--experimental-strip-types`) and Windows PowerShell for the one-command start. Tesseract is optional. The demo profile needs no database server.

```powershell
# Backend
python -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements.txt
copy backend\.env.example backend\.env      # add a GEMINI_API_KEY and/or GROQ_API_KEY if you have one

# Frontend
npm --prefix frontend install
copy frontend\.env.local.example frontend\.env.local

# Start both servers (builds the frontend the first time)
powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1
```

Then open http://localhost:3000.

**Start options:**
- `-Preset round2` turns on the round 2 features.
- `-Offline` uses saved answers only and calls no AI provider.
- `-GroqFirst` asks Groq before Gemini.
- `-Restart` stops anything already on ports 8000 and 3000 first.
- `-Rebuild` rebuilds the frontend after code changes.

Stop both servers with `scripts\stop-demo.ps1`.

Without API keys, the app still runs. Answers to the demo questions (except the Hindi fee question) come from the saved answers, and document reading falls back to Tesseract (if installed) or the labelled sample. The UI shows which one was used.

To run the servers by hand instead, use `backend\.venv\Scripts\python -m uvicorn app.main:app --port 8000` from `backend/` and `npm run dev` from `frontend/`.

The demo talk track, with what to do if something fails, is in [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Checks

```powershell
backend\.venv\Scripts\python -m pytest -q backend\tests            # 174 tests
npm --prefix frontend run lint
npx --prefix frontend tsc --noEmit -p frontend
npm --prefix frontend run build
node --experimental-strip-types --no-warnings --test frontend/tests/eligibility.test.mjs frontend/tests/prefill.test.mjs frontend/tests/tracker.test.mjs
backend\.venv\Scripts\python -I backend\scripts\verify_ui.py docs\screenshots\phase9\round1   # layout audit, frontend running
backend\.venv\Scripts\python -I backend\eval\run_rag_eval.py      # search evaluation, no API calls
backend\.venv\Scripts\python -I backend\eval\run_ocr_eval.py --max-gemini 0
```

The layout audit checks each screen for:
- horizontal overflow;
- the demo banner with "no money is charged";
- one header and one `<main>`;
- the right `lang` attribute;
- tap targets of at least 48 px;
- a bottom bar that never covers content.

Latest run (2026-12-11): 83 screens per preset, 0 problems. Screenshots are in [docs/screenshots/phase9/](docs/screenshots/phase9/).

## Repository layout

```
backend/      FastAPI app (app/), tests, eval scripts and results, helper scripts
backend/data/kb/            the 14 official pages as cleaned markdown (sources and dates inside)
backend/data/demo_cache/    saved real answers used when no AI provider answers
frontend/     Next.js app: pages (app/), components, typed API client (lib/api.ts), dictionaries
scripts/      start-demo.ps1 and stop-demo.ps1
docs/         architecture, round 2 setup, demo script, decisions log, progress log, screenshots
```

## Data and safety
- The knowledge base was fetched once from official government domains:
  - robots.txt was read first;
  - one request every 5 seconds;
  - at most 25 pages.
- Every URL, date and hash is in `backend/data/sources/MANIFEST.tsv`. The page text is not paraphrased.
- No real person's data is used anywhere. The cards and records say SPECIMEN.
- Secrets live only in `backend/.env` and `frontend/.env.local`, which git ignores. Gitleaks runs before every commit.
- Logs hold request IDs, routes and timings, never question text or personal data.
- The app does not automate real government portals and does not bypass any CAPTCHA.

## Project documents
[Architecture](docs/ARCHITECTURE.md) · [Round 2 setup](docs/ROUND2_SETUP.md) · [Demo script](docs/DEMO_SCRIPT.md) · [Decisions](docs/DECISIONS.md) · [Progress log](docs/SSIP_PROGRESS_LOG.md) · [Plan](docs/PLAN.md)
