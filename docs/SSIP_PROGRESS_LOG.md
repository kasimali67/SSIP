# EnigmaDoc: SSIP 2.0 PoC Progress Log

Project: "Blended RAG + Document Intelligence for Multilingual Government Form Automation" (SSIP 2.0 Proof of Concept, KPGU, sanctioned 8 June 2026).

Each entry records what was built, how to demo it, and what is still open. Numbers in this log come only from commands that were actually run on the stated date.

---

## 2026-12-09 — Phase 0: safety net, audit and baseline

### What was done
- Created the working branch `premium-redesign` from `main`. All uncommitted work that was sitting on `main` was committed there as one snapshot commit (`6e666c3`). `main` itself was not changed.
- Added `CLAUDE.md` (the project brief and working rules) to the repository root.
- Added `design-refs/` to `.gitignore` for private reference material. The folder does not exist yet.
- Stopped tracking `frontend/tsconfig.tsbuildinfo`. It was already listed in `.gitignore` but had been committed earlier, so every build changed it.
- Found and fixed the error behind the Next.js "1 Issue" indicator (see below).
- Took baseline screenshots of every route at 390 px and 1440 px wide.
- Audited the mock pages for real brand names and official-looking wording (no changes made yet).

### Current state of the product (honest summary)
- **Works:** backend test suite (17 tests), FastAPI server starts and `/health` responds, Next.js app builds and all 9 routes render. The 5-step demo journey (service, details, payment, processing, receipt) runs end to end in the browser. The Playwright submission worker only allows `localhost:3000` / `127.0.0.1:3000` as targets.
- **Sandbox / simulated:** DigiLocker verification (sandbox adapter with sample records), the payment step (no money moves, nothing is sent anywhere), the "government portal" (`public/mock-gov-portal.html`, a local page), the reference ID and receipt.
- **Not yet working as described in the brief:**
  - The chat on the service page starts from hard-coded sample document fields (`MOCK_OCR` in `components/chat/ChatInterface.tsx`) instead of the real document-reading endpoint.
  - The chat always asks questions in English (`queryRag(question, "en")`), and voice input is fixed to `en-IN`, so Hindi and Gujarati are not used from the chat. The floating assistant (`RagAssistant.tsx`) does pass the chosen language.
  - The knowledge base is 5 short checklist files (458 words in total). Four of them give the fee as "Demo fee ₹50". Two files cover ration cards.
  - Embeddings are English-only (`bge-small-en-v1.5`).
  - No accuracy or latency evaluation has been run yet. There are no evaluation numbers.
  - On a 390 px phone screen every page is 491 px wide: the top header and language switcher overflow by 101 px.

### The "1 Issue" fix
- Cause: the payment page and the receipt page read the saved application from the browser's session storage (and the receipt read the current time) while rendering. The server cannot see session storage, so it rendered an empty application while the browser rendered the saved one. React reported this as a hydration error, shown by Next.js as "1 Issue". It appeared when either page was opened or reloaded directly with an application in progress; it did not appear during normal click-through.
- Fix: both pages now read session storage (and the receipt reads the time) after the page has loaded in the browser. Files: `frontend/app/services/[serviceId]/payment/page.tsx`, `frontend/app/services/[serviceId]/receipt/page.tsx`.
- Checked by: a headless Playwright run of the whole journey, including a reload of the receipt page, and a direct load of every route with saved application data. The indicator no longer shows an issue on any route.

### Files changed in this phase
- `CLAUDE.md` (new), `.gitignore`, `docs/SSIP_PROGRESS_LOG.md` (new), `docs/screenshots/baseline/*.png` (new)
- `frontend/app/services/[serviceId]/payment/page.tsx`, `frontend/app/services/[serviceId]/receipt/page.tsx`
- `frontend/tsconfig.tsbuildinfo` (removed from version control, file kept locally)

### How to demo
1. `cd backend; .venv\Scripts\python -m uvicorn app.main:app --port 8000`
2. `cd frontend; npm run dev`, then open http://localhost:3000
3. Choose "New PAN Card", press "Proceed to Payment", press "Pay ₹50 via UPI" (simulated), wait for the processing screen, then reload the receipt page: no "Issue" indicator appears.

### Screenshots
`docs/screenshots/baseline/` contains `<route>-390.png` and `<route>-1440.png` for: home, login, upload, verify, digilocker-consent, service-pan-apply, payment, processing, receipt. Payment, processing and receipt were captured with a fake specimen application ("SPECIMEN TEST USER", reference "DEMO-2026-SPEC"). The DigiLocker consent page needs a link from the verify flow, so its baseline shows the "This link is not valid" state.

### Test results (run 2026-12-09)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 17 passed, 4 warnings (library deprecation and Windows symlink warnings), 84.5 s |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success: compiled, 9 app routes plus `/_not-found` |

Lint and type check were re-run after the two fixes and were still clean.

### Open issues found in this phase
- Mobile header overflow on every route (101 px at 390 px wide).
- On the service page at 390 px, the sticky "Proceed to Payment" button covers the "Verified Existing Details" heading.
- The service page renders its own `<main>` and header inside the layout's `<main>` and header, so there are two headers on screen ("SSIP GovTech" and the page's own). The home page also has two headers ("SSIP GovTech" and "EnigmaDoc AI").
- `backend/scripts/verify_ui.py` is out of date: it expects the old dark theme and the text "DEMO SANDBOX" on the home page, and now fails.
- `components/enigma/TelemetryBar.tsx` and `GlassCard.tsx` are not used by any page (dead code).
- Mock and payment pages use real brand and authority names and some official-sounding wording (full list in the Phase 0 report; to be fixed in a later phase).
- The global demo banner does not yet say "no money is charged".
- 12 local commits on `main` (plus this branch) are not on GitHub. Nothing has been pushed.
- `Tasks.md` still has every box unchecked.

---

## 2026-12-09 — Phase 0.5: design mockup and approved visual direction

### What was done
- Updated the "Known problems" list in `CLAUDE.md` with the Phase 0 findings: the "1 Issue" overlay is fixed; `TelemetryBar` and `GlassCard` are unused code and the live interface is a light slate/blue theme; the concrete payment and receipt page risks are listed; duplicate headers, the nested `<main>`, the sticky bar covering content, the 491 px page width at 390 px and the out-of-date `verify_ui.py` were added.
- Built a static design mockup, `docs/design/mockup.html` (plain HTML and CSS, Mukta / Mukta Vaani from Google Fonts, lucide icons). It shows five 390 px phone screens in Gujarati (language picker, landing, upload with camera, chat answer with source chips, document checklist) and a 1440 px desktop landing page in English. A toggle at the top switched between two colour directions: A (deep teal + marigold) and B (deep indigo + marigold). A second toggle changes the text size (A / A+ / A++).
- Every screen in the mockup carries a demo banner ("Demo / sandbox, not a government website, no money is charged"). All personal data is specimen data ("SPECIMEN PATEL", ID "XXXX XXXX 4321"). No real logos or emblems are used.
- Direction A (deep teal #0F5F5C + marigold #E3A21A) was reviewed and approved on 2026-12-09. The exact colours, radii, shadows and type scale were written into `CLAUDE.md` under "Approved design tokens".
- Changes made after the review: the desktop hero now shows a phone frame with the chat-answer screen instead of three floating cards (which overlapped), with a faint marigold glow and a 5 % opacity pattern of Gujarati and Devanagari letters behind it; each desktop service card shows how many documents are needed; the phone demo banner is one line; the checklist numbers were corrected ("3 જરૂરીમાંથી 2 તૈયાર", 1 required document left, 1 optional) and the optional item is now visible without scrolling.
- The document counts on the service cards (PAN 3, ration card 4, Aadhaar update 2, voter ID 3) are taken from the current checklist files in `backend/data/checklists/`. Those files are still short demo checklists (known problem 4), so the counts will change when the knowledge base is rebuilt.
- No application code was changed in this phase.

### Checks on the mockup (run 2026-12-09, `docs/design/check_mockup.py`, headless Chromium)
| Check | Default text size | A++ text size |
|---|---|---|
| Text below WCAG AA contrast | 0 | 0 |
| Lowest text contrast | 5.32:1 | 5.32:1 |
| Horizontal overflow or clipped text in 390 px phones | none | none |
| Phone buttons smaller than 48 px | none | none |
| Mukta Vaani (Gujarati) and Mukta (Hindi) loaded | yes | yes |
| Icons not rendered | 0 of 108 | 0 of 108 |

Key colour pairs for direction A: white on teal 7.47:1, teal on background 7.09:1, ink on background 17.06:1, muted text on background 5.66:1. Marigold on white is 2.22:1, so marigold is not used for text.

Problems the checks found and that were fixed: source and suggestion chips were 40 px tall (now 48 px); at A++ the language pill overflowed the header by 4 px and the one-line banner was clipped by 5 px (the pill now shows "ગુજ", and the banner wraps instead of clipping); at A++ the two-line chat header overflowed the fixed-height app bar (it now has a minimum height); the list cards touched the card above them because of a CSS margin reset.

### How to demo
Open `docs/design/mockup.html` in a browser (internet connection needed for fonts and icons). Use the buttons at the top to switch between directions A and B and the three text sizes.

### Screenshots
`docs/screenshots/mockup/` (direction A only): `mockup-A-overview.png`, `mockup-A-phone-1-language-390.png` to `mockup-A-phone-5-checklist-390.png` (at 2× pixel density), `mockup-A-desktop-landing-1440.png` and `mockup-A-textsize-A++-overview.png`.

### Test results (run 2026-12-09)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 17 passed, 2 warnings, 6.05 s |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success |

The application was not re-screenshotted in English, Hindi and Gujarati in this phase because no application code changed; the Phase 0 baseline screenshots still describe the app.

### Files changed in this phase
- `CLAUDE.md` (known problems updated; approved design tokens added)
- `docs/design/mockup.html` (new), `docs/design/check_mockup.py` (new)
- `docs/screenshots/mockup/*.png` (new)
- `docs/SSIP_PROGRESS_LOG.md`

### Open issues
- All known problems listed in `CLAUDE.md` remain open except the fixed "1 Issue" overlay. Applying the approved design to the app starts in Phase 1.
- The mockup loads fonts and icons from Google Fonts and unpkg, so it needs an internet connection. The app will bundle its own fonts and lucide-react icons.

---

## 2026-12-10 — Phase S: working setup and configuration skeleton

### What was done
- Saved the full build instructions for phases S to 9 as `docs/RUN_PROMPT.md`, created the step checklist `docs/PLAN.md` (Phases 0 and 0.5 ticked) and the decision log `docs/DECISIONS.md`.
- Added Claude Code project settings, `.claude/settings.json`. Common development commands (npm, npx, node, python, pip, pytest, alembic, uvicorn, playwright and the everyday git commands) run without a prompt. `git push` is denied, as is reading or editing `backend/.env` and `frontend/.env.local`. Claude's file tools cannot read or write anything outside the repository.
- Added a "Stop" notification. When Claude finishes and waits for input, the computer beeps once and shows a Windows notification, "EnigmaDoc: Claude is waiting" (`.claude/hooks/notify-waiting.ps1`). It runs in the background and needs no extra software.
- Added two sections to `CLAUDE.md`: "Operating mode" (how phases are run and the decision rules) and "Architecture profiles" (the demo and full set-ups).
- Extended the backend settings with the switches the later phases need: `APP_PROFILE` (demo or full), `FEATURE_PRESET` (round1 or round2), one `FEATURE_*` override per feature, the language-model chain (`LLM_PRIMARY`, `LLM_FALLBACK`, Gemini and Groq settings), and a SQLite file for the demo profile. All existing setting names still work. `backend/.env.example` and `frontend/.env.local.example` now list every setting with a comment.
- No user-facing behaviour changed in this phase. The new settings are read and tested, and the components that use them are built from Phase 1 onwards.

### Files changed
- New: `docs/RUN_PROMPT.md`, `docs/PLAN.md`, `docs/DECISIONS.md`, `.claude/settings.json`, `.claude/hooks/notify-waiting.ps1`, `backend/tests/test_config.py`
- Changed: `CLAUDE.md`, `.gitignore` (ignores `.claude/settings.local.json` and `.tmp/`), `backend/app/core/config.py`, `backend/app/config.py`, `backend/.env.example`, `frontend/.env.local.example`, `docs/SSIP_PROGRESS_LOG.md`

### How to check it
- Settings: `cd backend; .venv\Scripts\python -m pytest -q tests/test_config.py` (9 tests: presets, overrides, profile rules).
- Notification: run `powershell -NoProfile -File .claude\hooks\notify-waiting.ps1`. You hear a short beep and see the notification.

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 26 passed (17 existing + 9 new), 2 library deprecation warnings, 9.57 s |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success |
| Notification script | exit code 0 in 4 runs; 1.52 to 1.96 s per run (about 1.28 s of that is PowerShell starting) |

### Screenshots
None for this phase: no screen changed. The Phase 0 baseline screenshots still describe the app.

### Open issues
- The Groq default model (`openai/gpt-oss-120b`) has not yet been tested on Gujarati or Hindi. This is planned for Phase 2.
- The demo-profile SQLite database is configured but not yet used by the app. The switch-over is in Phase 2.
- All known problems listed in `CLAUDE.md` are still open. The redesign starts in Phase 1.

## 2026-12-10 — Phase 1: premium design system and citizen UI

### What was built
- **Design system.** The approved "premium civic" tokens are now the only theme: colours, radii, shadows and type sizes from `docs/design/mockup.html`. They live in `frontend/app/globals.css` and `frontend/tailwind.config.ts`. The old slate/blue theme (`civic-theme.css`), the dark "Command Centre" components (`TelemetryBar`, `GlassCard`) and the old step bars were deleted. The shadcn buttons, cards, inputs and badges were restyled to the tokens: buttons are 56px tall and every tap target is at least 48px.
- **One app shell on every screen.** It has a demo banner ("Demo / sandbox. Not a government website. No money is charged."), one header (EnigmaDoc wordmark, A / A+ / A++ text-size toggle, language pill) and a footer ("EnigmaDoc is an SSIP 2.0 proof of concept at KPGU.", GitHub link, demo notice). The duplicate page headers and the nested `<main>` are gone.
- **Language.** A full-screen language picker appears on the first visit. The choice is remembered and can be changed at any time from the language pill. Every visible string comes from the dictionaries, in English, Hindi and Gujarati (`frontend/lib/i18n/en.ts`, `hi.ts`, `gu.ts`). The page `lang` attribute follows the choice, so Gujarati text uses Mukta Vaani.
- **Text size.** A / A+ / A++ sets the page text to 100%, 112.5% or 125%. All sizes are in rem, so the whole layout grows. The header still fits on a 360px phone at A++.
- **Landing page** as in the mockup. The hero is in the chosen language with a smaller English line under it, followed by "Upload a document" and "Ask a question" buttons and three trust lines. On desktop, a phone frame shows an example chat answer (captioned "Example screen with specimen data"), with a faint marigold glow and a 5% Gujarati/Devanagari letter pattern. Below the hero are "How it works" in three steps and the services grid. Each service shows how many documents it needs; the counts come from the procedure checklists in `backend/data/checklists/`.
- **Restyled screens**, each with loading, empty and error states in three languages:
  - service details: two columns on desktop, sticky action bar on phones;
  - fee summary (demo), processing and demo acknowledgement;
  - upload with camera: viewfinder with corner guides, tips, editable fields with a "not read clearly" warning;
  - records check (sandbox), sandbox consent and sign-in.
- **New "Ask a question" page (`/ask`).** It replaces the floating chat button. Questions are sent in the chosen language, answers show their sources, and the voice input listens in the chosen language. The suggestion chips sit inside the question box, so the box can never cover them.
- **Removed real-looking mock elements:**
  - The payment page is now "Fee summary (demo)". It has no payment methods, no UPI/card/bank brands, no "Secure Checkout" and no "256-bit SSL" line. Above the button, "Demo, no money is charged" appears at body size. The button reads "Continue (demo)".
  - The receipt is now "Demo acknowledgement". It has no QR code, no "OFFICIAL" wording and no department row, and the fee reads "Fee (demo, not charged)".
  - Authority names appear only as "Issued by: …" on service cards and pages.
  - The OTP card reads "Enter the 6-digit demo OTP (sandbox)". The processing step no longer claims to submit anything.
  - `public/mock-uidai.html` was renamed to `public/mock-id-portal.html`, and the backend default portal address was updated. Both mock pages now carry a large "SANDBOX — not a government website. No money is charged." banner.
- **Layout bugs fixed:**
  - The routes no longer render 491px wide at 390px; there is no horizontal overflow at 360, 390, 768 or 1440px.
  - The phone action bar no longer covers content: it measures its own height, and the page gets matching bottom padding.
  - Above-the-fold content is no longer invisible before JavaScript loads.
- **Feature flags.** The app reads the flags from a new backend endpoint, `GET /api/config`; it falls back to `NEXT_PUBLIC_FEATURE_PRESET` when the backend is unreachable. Navigation hides features that are switched off, and their routes show a polite "Coming soon": sign-in is round 2 only.
- **`backend/scripts/verify_ui.py`** was rewritten as a repeatable screenshot and layout audit, replacing the stale dark-theme check.

### Files changed
- New (frontend): `components/shell/*` (DemoBanner, SiteHeader, SiteFooter, LanguagePill, LanguagePicker, TextSizeToggle, BottomActionBar, Wordmark, Providers, SkipLink), `components/common/*` (PageHeader, Section, StatCard, StepIndicator, States: SkeletonCard/EmptyState/ErrorState, FeatureGate/ComingSoon, IconTile, Chip, SummaryRow, DemoNotice), `components/home/*`, `components/ask/AskChat.tsx`, `app/ask/page.tsx`, `lib/i18n/en.ts`, `hi.ts`, `gu.ts`, `lib/features.tsx`, `lib/textSize.ts`, `lib/motion.ts`, `lib/speech.ts`
- New (backend): `app/routes/app_config.py`, `app/services/app_config.py`, `app/schemas/app_config.py`, `tests/test_app_config.py`
- Changed: `frontend/app/layout.tsx`, `globals.css`, `fonts.ts`, `page.tsx`, every page under `app/services/[serviceId]/`, `app/upload`, `app/verify`, `app/digilocker/consent`, `app/login`, `components/ui/*`, `components/chat/ChatInterface.tsx`, `components/civic/*`, `components/upload/DocumentUpload.tsx`, `components/verification/*`, `lib/LanguageContext.tsx`, `lib/i18n/dictionaries.ts`, `lib/api.ts`, `lib/services.ts`, `lib/utils.ts`, `tailwind.config.ts`, `public/mock-gov-portal.html`, `public/mock-id-portal.html` (renamed), `backend/app/main.py`, `backend/app/schemas/submission.py`, `backend/app/services/submission.py`, `backend/scripts/verify_ui.py`, `docs/design/compare_mockup.py`, `CLAUDE.md`, `docs/PLAN.md`, `docs/DECISIONS.md`
- Deleted: `frontend/app/civic-theme.css`, `components/enigma/GlassCard.tsx`, `components/enigma/TelemetryBar.tsx`, `components/layout/TopNav.tsx`, `components/journey/Stepper.tsx`, `components/civic/DemoModeBanner.tsx`, `components/civic/LanguageSwitcher.tsx`, `components/civic/StepProgress.tsx`, `components/chat/RagAssistant.tsx`

### How to demo it
1. `cd frontend; npm run build; npx next start -p 3000`, then open http://localhost:3000 in a private window. The language picker appears; choose ગુજરાતી.
2. Change the text size with A / A+ / A++ and the language with the pill in the header.
3. Open a service card. Fill in the details, choose "Continue to fee summary", then "Continue (demo)". The demo acknowledgement appears with a demo reference number.
4. Open "Ask a question". With the backend running, ask in Gujarati; the question is sent with `language=gu`.
5. Run the audit: `backend\.venv\Scripts\python backend\scripts\verify_ui.py` (frontend running on port 3000).

### Screenshots
- `docs/screenshots/phase1/`:
  - landing page at 360, 390, 768 and 1440px in EN, HI and GU;
  - service, fee summary, acknowledgement, upload, ask, records check and sign-in at 390 and 1440px in EN, HI and GU;
  - the first-visit language picker (390 and 1440px);
  - the landing page at A++ on a 360px phone.
- Side-by-side with the approved mockup: `compare-picker-390.png`, `compare-landing-gu-390.png`, `compare-upload-gu-390.png`, `compare-desktop-1440.png`.
- Audit report: `docs/screenshots/phase1/verify_ui_report.json`.

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 28 passed (26 earlier + 2 new for `/api/config`), 2 library deprecation warnings, 6.42 s |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success (11 routes) |
| `verify_ui.py` | 59 checks, 0 problems. Checked: no horizontal overflow, banner present, one header and one `<main>`, correct `lang`, all tap targets ≥ 48px, bottom bar never covers content |

### Open issues
- Hindi and Gujarati text was written with AI help and needs a native speaker's review: `frontend/lib/i18n/hi.ts`, `frontend/lib/i18n/gu.ts`, `LANGUAGE_SAMPLES` in `lib/i18n/dictionaries.ts`, and the example screen in `components/home/HeroPhone.tsx`.
- The service-page chat still uses a sample result for an attached document (clearly labelled "Sample details (demo)"). Phase 3 connects it to the real reading endpoint.
- The knowledge base, embeddings and evaluation (known problems 4 to 6) are still open. They are planned for Phases 2 to 4.

---

## 2026-12-10 — Phase 2: architecture core (demo and full profiles)

### What was built
- **Two profiles behind one setting.** `APP_PROFILE=demo` runs on a laptop with no database server; `APP_PROFILE=full` uses Supabase Postgres, pgvector and Sarvam. Each part (database, retrieval, language model, translation, speech, OCR, sign-in) has a small interface, and a factory picks the implementation from the settings. The existing code was moved behind these interfaces; the 28 earlier tests still pass unchanged.
- **Demo profile:**
  - a SQLite database file, created at start-up;
  - a local search index over the knowledge base and checklists, rebuilt automatically when the files change;
  - a language-model chain, Gemini then Groq, with timeouts and retries;
  - answers written directly in the user's language;
  - Gemini reading document photos;
  - a store of saved real answers, used when no provider can be reached.
- **Full profile** (tested only with simulated network calls, no real calls): Supabase Postgres with pgvector search, Sarvam translation, Sarvam speech-to-text and text-to-speech endpoints, and Supabase sign-in tokens (JWKS or the older shared secret).
- **Multilingual search.** The English-only embedding model was replaced by `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions, about 50 languages including Hindi and Gujarati). A Gujarati or Hindi question is searched as asked, without translating it first. Known problem 5 is fixed.
- **Every answer says who answered.** Responses carry `provider` (gemini, groq, saved_demo, or none) and `fallback_used`. If no official text matches the question, the language model is not called and the answer is "I could not find this in the official rules", in the chosen language.
- **`GET /health`** reports the profile, the preset, the active implementation of each part, the embeddings model, the index size and the number of saved answers. It never shows key values.
- **One ingest script** for both targets: `python scripts/ingest_documents.py --target local|pgvector`.
- **Documentation:** `docs/ARCHITECTURE.md` (diagrams of both profiles and what each part does) and `docs/ROUND2_SETUP.md` (Supabase set-up, migrations, ingest, switching to the full profile, and how to switch back).
- **Change after the real smoke test:** Gemini now asks for "low" thinking (`GEMINI_THINKING_LEVEL`). The time limit per call is 15 s, and a timed-out call is not retried, so the chain reaches Groq sooner.

### Real provider check (run 2026-12-10, `backend/scripts/smoke_llm.py`, 4 calls in total)
| Provider and model | First run | After the change |
|---|---|---|
| Groq `openai/gpt-oss-120b` | OK, 0.83 s | OK, 0.98 s |
| Gemini `gemini-3.8-flash` | Failed: timed out twice at 20 s | OK, 13.13 s (the first try got a "high demand" error and was retried) |

A separate diagnostic call with low thinking answered in 9.17 s; a call with default settings got a 503 "high demand" error. Gemini is slow and overloaded at the moment, so Groq answers faster. The provider order for the live demo is decided in Phase 4.

### Files changed
- New (backend): `app/services/llm/` (base, chain, gemini, openai_compatible), `app/services/retrieval/` (base, chunking, local_index, pgvector), `app/services/demo_cache.py`, `app/services/speech.py`, `app/services/system_status.py`, `app/routes/speech.py`, `app/schemas/speech.py`, `scripts/smoke_llm.py`, tests `test_auth.py`, `test_demo_profile_e2e.py`, `test_language_strategy.py`, `test_llm_chain.py`, `test_ocr_gemini.py`, `test_retrieval.py`, `test_sarvam.py`, `tests/conftest.py` (blocks real network calls in tests)
- Changed (backend): `app/core/config.py`, `app/core/security.py`, `app/db.py`, `app/main.py`, all models (portable column types), `app/routes/ocr.py`, `app/routes/rag.py`, `app/schemas/rag.py`, `app/services/embeddings.py`, `i18n.py`, `llm_client.py`, `ocr/providers.py`, `rag_engine.py`, `structuring.py`, `scripts/ingest_documents.py`, `requirements.txt` (added `aiosqlite`, `numpy`; `python-jose` replaced by `pyjwt[crypto]`), `.env.example`
- Changed (frontend): `lib/api.ts` (new response fields)
- New docs: `docs/ARCHITECTURE.md`, `docs/ROUND2_SETUP.md`

### How to demo it
1. `cd backend; .venv\Scripts\python -m uvicorn app.main:app --port 8000`
2. Open http://127.0.0.1:8000/health: profile `demo`, preset `round1`, LLM chain gemini → groq → saved_demo, OCR chain gemini_vision → tesseract → demo_fixture.
3. `cd backend; .venv\Scripts\python scripts\smoke_llm.py` prints OK or FAILED per provider (never the keys).

### Screenshots
- `docs/screenshots/phase2/`: every route at 390 and 1440 px (landing also at 360 and 768) in EN, HI and GU, the language picker, the landing page at A++. No screen changed in this phase; these confirm nothing broke.
- `docs/screenshots/phase2/health.json`: the `/health` response from 2026-12-10.

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 86 passed (28 earlier + 58 new), 3 warnings (2 library deprecations; fastembed notes the model's pooling), 8.25 s |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success (11 routes) |
| `verify_ui.py` | 59 checks, 0 problems |

### Open issues
- The knowledge base is still tiny: the local index holds 7 chunks. Phase 7 replaces it with official public pages.
- The OCR demo fixture still uses a realistic-looking name; Phase 3 changes it to specimen data.
- The full profile has only been tested with simulated network calls. It needs a Supabase project and a Sarvam key (see `docs/ROUND2_SETUP.md`).
- Gemini answered slowly on the test day (9 to 13 s).

## 2026-12-10 · Phase 3 · Multilingual chat, camera and checklist

### What was built
- **Chat reads real documents.** The service-page chat no longer starts from a hard-coded result. The citizen attaches a photo (or taps "Try with a sample document", which loads the SPECIMEN card), the backend reads it, and the chat shows the fields it found with how sure it is about each. Confirming fills the name and date of birth into the service form. Fixes known problems 1 and 2.
- **Language everywhere.** The chat and the Ask page send the chosen language with every question, and the answer comes back in that language. Each answer shows which service answered; a small tag appears when the backup service or a saved demo result was used.
- **Voice.** The microphone listens in the chosen language (en-IN, hi-IN or gu-IN), fixing known problem 3. It is hidden, with a short tip, in browsers without speech recognition. "Read aloud" uses the browser voice for that language (Sarvam voice in the full profile) and is hidden when no matching voice exists.
- **Sources and "not found".** Answers show chips for the official texts they used. Only texts close to the best match are cited (`RAG_RELATIVE_MARGIN=0.08`). A question the rules do not cover gets a clear "could not find this in the official rules" card instead of a guess.
- **Camera upload.** After taking or choosing a photo the citizen can rotate it and drag the four corners to crop. A new backend check (`POST /api/image/quality`) flags blurry, too dark or too bright photos and offers "Retake photo" or "Read it anyway".
- **Document checklist** (`/checklist/<service>`): required and optional documents in EN/HI/GU, tick boxes saved on the phone, a progress bar, Print, and "Send on WhatsApp" (a prefilled wa.me link; nothing is sent automatically). The lists come from the service checklists in `backend/data/checklists/`.
- **Specimen data.** The sample card, the reading fallback, the sandbox records and the tests now use "Specimen Kumar Patel" instead of a realistic name.
- **Fixes found during testing:** the backend refused the app when opened as 127.0.0.1 (CORS), so origins now come from settings. Gemini 3.8 was overloaded, so its retry now goes to `gemini-3.5-flash`. Raw Markdown in answers is now cleaned up.

### Real run (2026-12-10, `backend/scripts/phase3_screens.py`, saved in `docs/screenshots/phase3/phase3_run.json`)
| Screen | Result |
|---|---|
| Ask, Gujarati: "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?" | Answered by Gemini, no fallback; sources ration-card, ration-card-renewal |
| Ask, Hindi: "पैन कार्ड के लिए कौन से दस्तावेज़ चाहिए?" | Answered by Gemini, no fallback; sources ration-card, pan-apply (ranking issue, see open issues) |
| Ask, English: Aadhaar address update | Answered by Gemini, no fallback; source aadhaar-update |
| Ask, English: "Who won the cricket world cup in 2011?" | Not found; no AI call made, no sources |
| Upload, Gujarati, SPECIMEN card | Name read as "Specimen Kumar Patel" |
| Checklist in GU/HI/EN | WhatsApp link correct in all three |

### Files changed
- New (backend): `app/services/image_quality.py`, `app/schemas/image_quality.py`, `app/routes/image_quality.py`, `scripts/make_specimen_card.py`, `scripts/phase3_screens.py`, tests `test_image_quality.py`, `test_cors.py`, `test_relevance_filter.py`
- Changed (backend): `app/core/config.py`, `app/main.py`, `app/services/llm/gemini.py`, `rag_engine.py`, `i18n.py`, `digilocker/client.py`, `ocr/providers.py`, `structuring.py`, `scripts/verify_ui.py`, `.env.example`, tests `test_ocr.py`, `test_verification.py`, `test_llm_chain.py`
- New (frontend): `components/answer/AnswerCard.tsx`, `components/upload/PhotoEditor.tsx`, `lib/useVoiceInput.ts`, `lib/useReadAloud.ts`, `lib/checklists.ts`, `app/checklist/[serviceId]/page.tsx`, `public/demo/specimen-card.png`
- Changed (frontend): `components/chat/ChatInterface.tsx` (rewritten), `components/ask/AskChat.tsx`, `components/upload/DocumentUpload.tsx` (rewritten), `app/services/[serviceId]/page.tsx`, `lib/api.ts`, `lib/i18n/en.ts`, `hi.ts`, `gu.ts`
- New: `docs/demo/specimen-card.png`

### How to demo it
1. Start the backend (`cd backend; .venv\Scripts\python -m uvicorn app.main:app --port 8000`) and the frontend (`npm --prefix frontend run start -- -p 3000`).
2. Choose ગુજરાતી, open "Ask a question" and ask "રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?". The answer is in Gujarati with source chips.
3. Ask "Who won the cricket world cup in 2011?": the "could not find this" card appears.
4. Open Upload, tap "Try with a sample document", rotate or crop, then "Read my document".
5. Open a service (Ration card), tap "Try with a sample document" in the chat, confirm; the form fills in. Then "See document checklist", tick an item, try Print and WhatsApp.

### Screenshots
- `docs/screenshots/phase3/`: every route at 390 and 1440 px in EN/HI/GU (landing also 360 and 768, and A++), plus the flows at 390 px: `ask-gu/hi/en`, `ask-not-found-en`, `upload-camera-gu`, `upload-editor-gu`, `upload-result-gu`, `service-chat-sample-gu`, `checklist-gu/hi/en`.

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 105 passed (86 earlier + 19 new), 3 warnings (library deprecations) |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success (12 routes) |
| `verify_ui.py` | 65 checks, 0 problems |

### Open issues
- For the Hindi PAN question the ration-card checklist ranks above the PAN checklist, so both are cited. Keyword ("blended") retrieval and the real knowledge base (Phase 7) should fix this.
- Read aloud depends on the phone or computer having a Hindi or Gujarati voice; headless test browsers have none, so the button does not appear in the screenshots.
- The image-quality limits were measured on synthetic images only, not on real phone photos.
- Gemini 3.8 was overloaded on the test day (503 errors in the diagnostic calls); the screenshot run's answers still came from Gemini. The provider order for the live demo is set in Phase 4.
- Needs native review (Hindi and Gujarati written by the assistant): the Phase 3 strings in `frontend/lib/i18n/hi.ts` and `gu.ts`, the Hindi/Gujarati text in `frontend/lib/checklists.ts`, and the Gujarati lines on the SPECIMEN card.

## 2026-12-10 · Phase 4 · Round 1 demo pack

### What was built
- **Demo defaults.** The backend, both `.env.example` files and the frontend fallback all default to `APP_PROFILE=demo` and `FEATURE_PRESET=round1`.
- **Demo story.** The ration card is the best-covered service (new card and renewal texts). The Ask page suggestions are now three ration-card questions in each language. `backend/scripts/record_demo_cache.py` recorded live answers to all 9 of them, plus one off-topic question, into `backend/data/demo_cache/` (10 files). A test keeps the recorded questions identical to the on-screen suggestions. The SPECIMEN card is `docs/demo/specimen-card.png`.
- **One-command start.** `scripts/start-demo.ps1`:
  - sets the demo profile for the two servers only, without touching `.env`;
  - builds the frontend if needed, starts the backend and frontend, waits until both answer, prints what the backend reports and opens the browser.
  - Options: `-Offline` (no AI provider is called; saved answers are used and labelled), `-GroqFirst` (for days when Gemini is rate-limited), `-Restart`, `-Rebuild`, `-NoBrowser`.
  - `scripts/stop-demo.ps1` stops both servers.
- **Reset demo.** A footer link, shown only in the demo profile. It clears the language, text size, checklist ticks and read details, then reloads at the language picker.
- **Improvements found while rehearsing:**
  - When the official text does not answer a question, the AI now replies with a fixed marker and the app shows its "could not find this" card. Before, two answers said so in free text but were still shown as found, with sources.
  - The AI now sees the rest of a cited document. "How long does a ration card renewal take?" had been answered "not in the context" although the text says fifteen to thirty working days.
  - Offline document reading picks the clearest name line, not the first one. Without Gujarati language data, Tesseract turns the Gujarati name into noise.
  - Name extraction keeps every printed word (the AI had dropped "Specimen").
  - The AI is told to write every sentence in the user's language.
  - The home page illustration no longer shows a round-2 button.
  - Provider failures are logged with their HTTP code.
- **Demo script:** `docs/DEMO_SCRIPT.md`, round 1 section. It covers what to click and say per step (5 minutes), what to do if something fails, and six likely faculty questions with honest answers.

### Rehearsals (run 2026-12-10, `backend/scripts/demo_rehearsal.py`)
| Run | Machine time | Document read | Answers |
|---|---|---|---|
| Online | 36.9 s | Tesseract (Gemini vision returned 429), name "Specimen Kumar Patel" | Gujarati, Hindi, English all answered by Groq (Gemini returned 429), with sources; cricket question refused without any AI call |
| Offline (`-Offline`) | 18.7 s | Tesseract, name "Specimen Kumar Patel" | All three replayed and labelled "Saved demo result"; cricket question refused |

The machine time is the time the app itself needs. The talk track in `docs/DEMO_SCRIPT.md` is planned for 5:00.

### Real provider calls this phase
- About 23 answered calls, slightly over the ~20 guideline:
  - 13 recording the demo answers;
  - 1 diagnostic;
  - 4 in a first online rehearsal;
  - 1 in a rehearsal that stopped on a script error;
  - 4 in the final online rehearsal.
- Mostly Groq, plus 5 answers from Gemini. Further Gemini attempts were refused with HTTP 429 "too many requests" on both `gemini-3.8-flash` and `gemini-3.5-flash`.
- The off-topic question never calls an AI.

### Files changed
- New: `scripts/start-demo.ps1`, `scripts/stop-demo.ps1`, `backend/scripts/record_demo_cache.py`, `backend/scripts/demo_rehearsal.py`, `backend/data/demo_cache/*.json` (10), `docs/demo/recording-2026-12-10*.json`, `docs/DEMO_SCRIPT.md`, `frontend/lib/resetDemo.ts`, tests `test_demo_story.py`, `test_structuring_rules.py`
- Changed (backend): `app/core/config.py` (`DEMO_OFFLINE`), `app/services/llm/chain.py`, `gemini.py`, `openai_compatible.py`, `rag_engine.py`, `i18n.py`, `structuring.py`, `ocr/providers.py`, `system_status.py`, `.env.example`, tests `test_llm_chain.py`, `test_demo_profile_e2e.py`, `test_relevance_filter.py`
- Changed (frontend): `components/shell/SiteFooter.tsx`, `components/home/HeroPhone.tsx`, `lib/checklists.ts`, `lib/i18n/en.ts`, `hi.ts`, `gu.ts`

### How to demo it
See `docs/DEMO_SCRIPT.md`. In short:
1. `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1`.
2. Follow the story.
3. Press **Reset demo** between runs.

### Screenshots
- `docs/screenshots/demo/online/`: every story step at 390 px, plus the desktop home page, with `rehearsal.json`.
- `docs/screenshots/demo/offline/`: the same steps with the providers off.
- `docs/screenshots/demo/verify/`: every route at 390 and 1440 px in EN/HI/GU (65 screens).

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 114 passed (105 earlier + 9 new), 3 warnings (library deprecations) |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success |
| `verify_ui.py` | 65 checks, 0 problems |

### Open issues
- The Gemini key returned HTTP 429 for most of the day. The cause (per-minute or daily free-tier limit) is not confirmed. Groq answered instead, and the app showed the "backup service" tag.
- With Groq, one live Gujarati answer kept long English phrases. The prompt now asks for every sentence in the user's language; this has not been re-checked with a real call yet.
- Tesseract on this laptop has no Gujarati or Hindi language data, so offline reading gets only the English lines of a card.
- Saved answers exist only for the 9 suggestion chips. Typed questions need a live provider, except refusals.
- The knowledge base is still the round 1 demo text ("Demo fee ₹50"). Phase 7 replaces it.
- Needs native review: the new Hindi/Gujarati suggestion chips and the "Reset demo" strings (`frontend/lib/i18n/hi.ts`, `gu.ts`).

## Phase 5 — Round 2 citizen features (2026-12-10)

### What was built
All five features are behind the round 2 preset (`FEATURE_PRESET=round2`); round 1 shows none of them.
- **Eligibility helper** (`/eligibility`): five short questions (age group, lives in Gujarat, documents already held, moved house, wants ration). Typed rules in `frontend/lib/eligibility.ts`, no AI. Each result shows the reason, the documents to keep ready, links to the service and its checklist, the procedure note the rule comes from and the official site named in it. The page says it is a guide, not an official decision. Answers are not saved or sent.
- **Answer feedback**: "Useful / Not useful" under every answer. Stored in `audit_log` (`answer_feedback`) with only: useful or not, language, provider, found, and the ids of the cited files. No question text, no user id, no IP. `GET /api/feedback/summary` gives counts per language for the Impact page (Phase 8).
- **Practice PDF**: `/services/<id>/prefill` makes a one-page SPECIMEN practice copy of the citizen's details in the browser (pdf-lib). It says "SPECIMEN - PRACTICE COPY - NOT A GOVERNMENT FORM" and tells the citizen to copy the details onto the official form and submit it themselves. Nothing is submitted anywhere. Gujarati/Hindi values are left as "(write by hand)" because the PDF library cannot draw those scripts correctly.
- **Application tracker** (`/track`): a timeline per demo application, stored only on the device. Only "details prepared" is automatic; the citizen ticks the later steps (documents ready, submitted, acknowledgement received, decision). The page says EnigmaDoc cannot see an office's status.
- **Installable app**: web app manifest, icons made from the EnigmaDoc mark, a service worker and an offline page in Gujarati, Hindi and English. The worker caches pages and build files only, never answers or documents. With round 1 the worker is removed.
- `scripts/start-demo.ps1 -Preset round2` starts the round 2 preset; the script rebuilds the frontend when the existing build was made for the other preset.

### Files changed
- New (frontend): `app/eligibility/page.tsx`, `app/track/page.tsx`, `app/services/[serviceId]/prefill/page.tsx`, `components/answer/FeedbackButtons.tsx`, `components/shell/PwaSetup.tsx`, `lib/eligibility.ts`, `lib/prefill.ts`, `lib/tracker.ts`, `public/manifest.webmanifest`, `public/sw.js`, `public/offline.html`, `public/icons/*`, tests `tests/eligibility.test.mjs`, `tests/prefill.test.mjs`, `tests/tracker.test.mjs`
- Changed (frontend): `app/page.tsx` ("More help" section), `app/layout.tsx`, `app/services/[serviceId]/receipt/page.tsx`, `components/answer/AnswerCard.tsx`, `components/shell/SiteHeader.tsx`, `components/shell/SiteFooter.tsx`, `lib/api.ts`, `lib/resetDemo.ts`, `lib/i18n/en.ts`, `hi.ts`, `gu.ts`, `package.json` (pdf-lib)
- New (backend): `app/routes/feedback.py`, `app/schemas/feedback.py`, `app/services/feedback.py`, `tests/test_feedback.py`, `scripts/make_pwa_icons.py`, `scripts/phase5_screens.py`
- Changed: `backend/app/main.py`, `scripts/start-demo.ps1`

### How to demo it
1. `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Preset round2` (add `-Offline` to use only saved answers).
2. Home page → "More help" → "What can I apply for?"; answer the five questions.
3. Ask a question → tap "Useful".
4. Go through a service to the demo acknowledgement → "Practice form (PDF)" → Download; then "My applications" and tick a step.
5. In Chrome, the footer shows "Install app" when the browser offers installation.

### Screenshots
- `docs/screenshots/phase5/`: home, eligibility (question 1 and results), answer with feedback, practice PDF page, demo acknowledgement, tracker and offline page, each in EN/HI/GU at 390 px; `specimen-practice-form-ration-card.pdf` (sample output); `phase5_run.json` and `phase5_round1_check.json` (what was checked).

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| `pytest -q` (backend) | 117 passed at the end of Phase 5 (114 + 3 feedback tests) |
| Frontend rule tests (Node test runner) | 13 passed (eligibility 6, practice PDF 3, tracker 4) |
| `npm run lint` | No ESLint warnings or errors |
| `npx tsc --noEmit` | No errors |
| `npm run build` | Success (built by `start-demo.ps1` for round 2 and again for round 1) |
| Round 2 screen run | 18 screens, no horizontal overflow at 390 px; service worker registered; manifest served |
| Round 1 check | No manifest, no service worker, no "More help" section; `/eligibility`, `/track` and the practice PDF page show "Coming soon" |

### Open issues
- The first round 1 check found a service worker registered (the build-time fallback preset was round 2). Fixed: the app now waits for the backend's flags before registering, and the start script rebuilds when the preset changes. The re-check shows no worker.
- Eligibility rules cover only the four services in the app and are based on the round 1 demo procedure notes; Phase 7 replaces those notes with official pages.
- The practice PDF prints Latin letters only (Gujarati/Hindi values are left for handwriting).
- Needs native review: all new Hindi/Gujarati strings (eligibility, feedback, practice PDF, tracker, offline page, "More help") in `frontend/lib/i18n/hi.ts`, `gu.ts` and `frontend/public/offline.html`.

## Phase 6 — Backend polish (2026-12-10)

### What was built
- One error shape for every failure: `{code, message, details}`, with `details.request_id`. Validation errors list only the field, type and message; unexpected errors return a generic message.
- Request IDs: every response carries `X-Request-ID` (a valid incoming one is kept). The backend writes one JSON log line per request (method, route, status, duration in ms); no IP address or query text is logged.
- Streamed answers (round 2 `streaming` flag): `POST /api/rag/stream` sends the answer as it is written (Groq and Gemini streams). If no provider answers, it replays the saved demo answer. The `/ask` page shows the text as it arrives; the service-page chat keeps the normal request.
- Per-IP limits: 10 document readings and 30 answers per minute (configurable). Uploads must be JPG, PNG or WebP (checked by the file's first bytes) and at most 10 MB.
- A 10-minute in-memory answer cache keyed on question, language and service. Saved demo replays are never cached.
- Dependency audit: safe npm and Python security updates applied; the remaining items need major upgrades (Next 16, ESLint 9, Pillow 13, filelock 4) and are listed in DECISIONS.md.

### Files changed
- Backend: `app/core/request_context.py`, `app/core/errors.py`, `app/core/rate_limit.py`, `app/core/uploads.py`, `app/services/answer_cache.py`, `app/services/rag_engine.py`, `app/services/llm/{base,openai_compatible,gemini,chain}.py`, `app/routes/{rag,ocr,image_quality}.py`, `app/schemas/rag.py`, `app/core/config.py`, `app/main.py`, `.env.example`, `requirements.txt`, new `requirements-dev.txt`.
- Tests: `tests/conftest.py`, new `test_errors_and_request_ids.py`, `test_streaming.py`, `test_rate_limit_and_uploads.py`, `test_answer_cache.py`; `test_demo_profile_e2e.py` turns the cache off in its environment.
- Frontend: `lib/api.ts` (`streamRag`, `askQuestion`), `components/ask/AskChat.tsx`, `components/chat/ChatInterface.tsx`, `app/services/[serviceId]/page.tsx`, dictionaries (`ask.rateLimited`), `package-lock.json`.
- Check script: `backend/scripts/phase6_check.py`.

### How to demo it
1. `powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -Offline -NoBrowser`
2. Open http://localhost:3000/ask and ask "What documents do I need for a ration card?". The answer arrives through the stream (offline it is the saved demo answer, with its tag).
3. `backend/.venv/Scripts/python backend/scripts/phase6_check.py` repeats this in EN/HI/GU at 390 and 1440 px and checks the request ID and the error shape for a renamed text file.

### Screenshots
- `docs/screenshots/phase6/ask-stream-{en,hi,gu}-{390,1440}.png`, results in `docs/screenshots/phase6/phase6_run.json`.

### Test results (run 2026-12-10)
| Check | Result |
|---|---|
| Backend `pytest -q` | 138 passed |
| Frontend `npx tsc --noEmit` | no errors |
| Frontend `npm run lint` | no warnings or errors |
| Frontend `npm run build` | built (Next.js 15.5.29) |
| Browser check (offline, round 2) | 6 of 6 screens used `/api/rag/stream` (200, `text/event-stream`, request ID present), no fallback to `/query`, 0 px horizontal overflow; `X-Request-ID` echoed; a text file named `.png` got 415 with `{code, message, details.request_id}` |
| `pip check` / `pip-audit -r requirements.txt` | no broken requirements / no known vulnerabilities |
| `npm audit` after non-forced fix | 7 left (1 high in the postcss copy inside Next, 6 moderate in eslint 8's glob); fixes need major upgrades |

No live AI provider was called in this phase; the browser check ran offline.

### Open issues
- Rate limits and the answer cache live in one process's memory; a multi-instance or proxied deployment needs a shared store and the proxy's client address header.
- The npm and Python items that need major upgrades (see DECISIONS.md).
- Needs native review: the new `ask.rateLimited` strings in Hindi and Gujarati.

## Phase 7 — Real knowledge base from official public pages (2026-12-10 to 2026-12-11)

### What was built
- The assistant now answers only from 14 official public pages, replacing the 5 short demo checklists. Sources: UIDAI (Aadhaar update process and the list of accepted documents), Income Tax e-Filing (Instant e-PAN help and user manual), Election Commission (Form 6 guidelines and electoral-roll FAQ), National Scholarship Portal (two FAQs), and the Ahmedabad Collectorate (new ration card, income, domicile, SC/ST and non-creamy-layer certificates, and the Social Security branch for pensions).
- Pages were fetched once by `backend/scripts/fetch_sources.py`: official government domains only, robots.txt read first, one request every 5 seconds, a descriptive user agent with no personal details, at most 25 pages. 20 pages were requested in total. Every URL, date, hash and robots verdict is in `backend/data/sources/MANIFEST.tsv`.
- Pages that were not what we asked for were dropped and are never cited: three ration-card pages that returned the site's "Page Not Found" page, two Digital Gujarat pages that said "under construction", and one myScheme page whose text loads only with JavaScript. One replacement page was tried per affected topic.
- `backend/scripts/build_kb.py` turns each page into clean markdown in `backend/data/kb/<service>/` with front-matter (title, official URL, fetch date, language, service, publisher, hash). The raw downloads stay on the laptop and are not committed.
- The old demo checklists were retired. They are now test fixtures only and are no longer indexed or cited.
- Blended retrieval: the multilingual search is combined with a keyword step that recognises service names in English, Hindi and Gujarati, and every chunk carries a three-language service label. On 16 development questions (not an evaluation), search alone put the right page first for 13 of them and the blended search for all 16; the off-topic question is still refused. Phase 8 measures both properly.
- Citizen screens follow the official pages: the document checklists are rewritten item by item and link to their pages, "N documents needed" is computed from the checklist (PAN 3, ration card 2, Aadhaar update 1, voter ID 3), and the eligibility rules cite the official page. Instant e-PAN is no longer suggested to under-18s, because the page says minors are not eligible. The Ask-page suggestions and the landing-page example now use questions the official ration-card page answers.
- Answer source chips link to the official page in both profiles: a new database migration stores the page title and URL with each chunk for the Supabase (pgvector) setup.

### Files changed
- Knowledge base: new `backend/data/kb/` (14 pages + README), `backend/data/sources/MANIFEST.tsv`, `.gitignore` (raw sources ignored).
- Backend: new `app/services/retrieval/blend.py`, `app/services/retrieval/chunking.py`, `app/services/rag_engine.py`, `app/services/retrieval/pgvector.py`, `app/models/document_chunk.py`, new migration `alembic/versions/b7e4c2d9a1f6_chunk_title_and_source_url.py`, `app/core/config.py`, `.env.example`.
- Scripts: `fetch_sources.py`, `build_kb.py`, `ingest_documents.py`, `record_demo_cache.py`, new `kb_probe.py`, `peek_html.py`, `find_in_html.py`, `phase7_screens.py`.
- Tests: new `tests/test_blend.py`; the old checklists moved to `tests/fixtures/checklists/` (four tests read them from there; no assertion changed); `test_retrieval.py` (pgvector title and URL).
- Frontend: `lib/checklists.ts`, `lib/services.ts`, `lib/eligibility.ts`, `app/checklist/[serviceId]/page.tsx`, `app/eligibility/page.tsx`, `app/page.tsx`, `components/home/HeroPhone.tsx`, dictionaries, `tests/eligibility.test.mjs`.
- Docs: `DECISIONS.md`, `DEMO_SCRIPT.md`, `ARCHITECTURE.md`, `ROUND2_SETUP.md`, `CLAUDE.md`.

### How to demo it
1. `powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -GroqFirst -NoBrowser`
2. Open http://localhost:3000/ask and tap "What is the fee for a new ration card?". The answer lists the fee per card category and the source chip opens the Collectorate page.
3. Open a service's checklist (for example `/checklist/aadhaar-update`): the items and the link at the bottom come from the official page.
4. `backend/.venv/Scripts/python -I backend/scripts/kb_probe.py` shows which page each test question retrieves, with and without (`--dense-only`) the keyword step.

### Screenshots
- `docs/screenshots/phase7/`: home at 390 and 1440 px, checklists, eligibility results and live answers in EN/HI/GU. What was checked is in `phase7_run.json`.

### Test results (run 2026-12-11)
| Check | Result |
|---|---|
| Backend `pytest -q` | 157 passed |
| Frontend `npx tsc --noEmit` | no errors |
| Frontend `npm run lint` | no warnings or errors |
| Frontend `npm run build` | built (Next.js 15.5.29) |
| Frontend rule tests (`node --test`) | 15 passed (eligibility 8, prefill 3, tracker 4) |
| Layout audit (`verify_ui.py --quick`) | all 32 screens OK |
| Browser check (round 2, online) | 4 live answers (Groq), all found, each source chip links to the right official page; 0 px horizontal overflow on every screen |

Live AI calls in this phase: 4 (the screenshot answers). No paid service was used.

### Open issues
- Topics with no usable official page are left out: caste certificates for SEBC and unreserved classes, ration-card renewal and changes, and Gujarat state pension portals.
- The Collectorate pages describe Ahmedabad district's procedure; other districts may differ.
- The saved demo answers were removed because they cited the retired checklists. They are re-recorded in Phase 9.
- Needs native review: the Hindi/Gujarati keywords and service labels in `blend.py`, the Hindi/Gujarati checklist text not copied from the official page, the new eligibility reasons, the new Ask-page suggestions and `checklist.source`.

## Phase 8 — Evaluation and Impact page (2026-12-11)

### What was built
- An evaluation set of 103 questions in `backend/eval/questions.jsonl`: 37 English, 33 Hindi, 33 Gujarati. 88 have an answer in the official pages and 15 do not (14.6%). Each answerable question names the official page that holds the answer and the key fact the answer must contain. The Hindi and Gujarati questions are marked for native review.
- `backend/eval/run_rag_eval.py` measures the search on all 103 questions without any API call (dense search alone and the blended search the app uses), and sends the 18 questions marked "live" to the running app to check the full answer. Results are saved with the date in `backend/eval/results/2026-12-11.json` and `.md`.
- `backend/eval/run_ocr_eval.py` makes 50 clearly fake SPECIMEN identity cards (English, Hindi, Gujarati; 12 clear, 14 tilted, 12 blurred, 12 dark) and measures how often name, date of birth, gender and the last 4 ID digits are read correctly. Results: `backend/eval/results/2026-12-11-ocr.json` and `.md`.
- The OCR evaluation found a real bug: the straightening step turned tilted photos the wrong way and doubled the tilt. It is fixed and covered by a new test. The run before the fix is kept (`2026-12-11-ocr-before-deskew-fix.*`).
- A new Impact page (`/impact`, round 2 only) shows how the system works, how data is protected, the latest evaluation tables with date and size, the answer-rating counts and the current system status. Its data comes from a new `GET /api/impact` endpoint that reads only the dated result files, so the page cannot show a figure that no script produced.

### Results (run 2026-12-11; every figure is from the files above)
| Search (all 103 questions, no API calls) | Right page first | Right page in top 5 | MRR |
|---|---|---|---|
| Dense search only | 72.7% | 84.1% | 0.773 |
| Blended search (used by the app) | 81.8% | 89.8% | 0.850 |
| Blended, English / Hindi / Gujarati | 90.6% / 85.7% / 67.9% | 96.9% / 92.9% / 78.6% | 0.930 / 0.893 / 0.717 |

- Search time: median 12-13 ms per question on the laptop.
- Of the 15 questions the pages cannot answer, 4 (26.7%) were stopped before the AI because no page was close enough; the AI must decline the other 11.
- Live answers (18 questions, 6 per language, Groq): 16 answers from the model and 2 stopped before it. The key fact was in the answer for 13 of 15 answerable questions (86.7%; English 5/5, Hindi 5/5, Gujarati 3/5). All 3 unanswerable questions got the "not in the official pages" reply. Median answer time 1,093 ms, 90th percentile 1,724 ms.
- OCR (Tesseract, 50 cards, after the fix): all four fields right on 88% of cards (64% before the fix). Name 92%, date of birth 98%, gender 98%, ID last 4 98%. Clear and dark cards 100%, tilted 92.9%, blurred 58.3%. 4 values were read wrongly and all 4 were marked "please check".
- 4 cards went through the running app's own reading chain. Gemini vision did not answer, so Tesseract read three and the labelled demo fixture answered for one.

### Files changed
- New: `backend/eval/questions.jsonl`, `backend/eval/run_rag_eval.py`, `backend/eval/run_ocr_eval.py`, `backend/eval/results/` (4 result files and 4 tables), `backend/app/schemas/impact.py`, `backend/app/services/impact.py`, `backend/app/routes/impact.py`, `frontend/app/impact/page.tsx`, `backend/scripts/deskew_probe.py`, `backend/scripts/phase8_screens.py`, tests `test_eval_metrics.py`, `test_ocr_deskew.py`, `test_impact.py`.
- Changed: `backend/app/services/ocr_engine.py` (deskew fix), `backend/app/main.py`, `backend/scripts/verify_ui.py` (audits `/impact`), `frontend/lib/api.ts`, `frontend/app/page.tsx`, `frontend/components/shell/SiteFooter.tsx`, dictionaries, `docs/DECISIONS.md`.

### How to demo it
1. `powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Preset round2 -GroqFirst -NoBrowser`
2. Open http://localhost:3000/impact (or "How well it works" in the footer or the home page's "More help").
3. Re-run the numbers: `backend/.venv/Scripts/python -I backend/eval/run_rag_eval.py` (no API calls; add `--live` for the 18 live answers) and `backend/.venv/Scripts/python -I backend/eval/run_ocr_eval.py --max-gemini 0`.

### Screenshots
- `docs/screenshots/phase8/`: the Impact page in EN/HI/GU at 390 and 1440 px, and the home "More help" links. Checks are in `phase8_run.json` (0 px overflow, both tables present, no console errors).

### Test results (run 2026-12-11)
| Check | Result |
|---|---|
| Backend `pytest -q` | 172 passed |
| Frontend `npx tsc --noEmit` | no errors |
| Frontend `npm run lint` | no warnings or errors |
| Frontend `npm run build` | built (Next.js 15.5.29) |
| Frontend rule tests (`node --test`) | 15 passed |
| Layout audit (`verify_ui.py --quick`) | all 35 screens OK (now includes `/impact`) |

Real API calls in this phase: 16 Groq answers and 4 OCR requests to the running app (20 in total). No paid service was used.

### Open issues
- Gujarati questions are the weakest (78.6% right page in top 5). 9 answerable questions missed their page; most went to the long electoral-roll FAQ or the scholarship FAQ. The search was deliberately not tuned on these test questions.
- 11 of 15 unanswerable questions still reach the AI, which then has to decline. In the live sample it always did, but that sample is small.
- Blurred photos are the hardest case for Tesseract (58.3% of cards fully right). Hindi and Gujarati language data for Tesseract is not installed on the laptop.
- Gemini vision was not available during the OCR run (the free-tier quota problem noted in PLAN.md), so there is no Gemini OCR figure.
- The OCR cards are clean computer images with added distortions, not phone photos; real-world accuracy will be lower.
- Needs native review: the 66 Hindi/Gujarati evaluation questions, the Hindi/Gujarati card labels in `run_ocr_eval.py`, and the Impact page strings.

## Phase 9 — Final checks, demo pack and README (2026-12-11)

### What was built
- **Saved demo answers re-recorded.** The 9 suggestion questions (3 per language) and the off-topic question were recorded again with Groq, this time against the 14 official pages, into `backend/data/demo_cache/` (10 files). The Hindi fee answer was recorded a second time because it used an odd word for the Antyodaya category; the second recording said the same, so it was kept as recorded and noted in the demo script. Saved answers are never edited by hand.
- **`scripts/start-demo.ps1 -Record`** turns on recording for one run, so the recording no longer needs a settings change.
- **Rehearsal repeated** with `backend/scripts/demo_rehearsal.py`. The script now ticks the checklist item `residence`, which comes from the official ration-card page.
- **Demo script** (`docs/DEMO_SCRIPT.md`):
  - the new rehearsal times;
  - the measured evaluation figures as the answer to "How accurate is it?";
  - a new 5-minute round 2 section that uses the real button labels (eligibility helper, practice PDF, tracker, Impact page, install).
- **README rewritten from scratch.** It covers:
  - what works in round 1 and in round 2;
  - what is sandbox or mock;
  - what is built but not yet tried with real accounts (full profile);
  - what is not done;
  - the dated evaluation results, the profile and preset table, how to run it, the checks, and data and safety.
- **Tasks.md**: 5 of 9 items are ticked, each with the evidence in brackets. The other 4 are left open with the reason: migration not run on Supabase, no push, submission endpoint not used by the screens, no cloud deployment.
- The layout audit (`verify_ui.py`) now also covers `/eligibility` and `/track`.

### Rehearsals (run 2026-12-11)
| Run | Machine time | Document read | Answers |
|---|---|---|---|
| Online (`-GroqFirst`) | 29.0 s | Tesseract (Gemini vision did not answer), name "Specimen Kumar Patel" | Gujarati, Hindi and English answered by Groq from the official ration-card page; the off-topic question was declined |
| Offline (`-Offline`) | 20.0 s | Tesseract, name "Specimen Kumar Patel" | All replayed from saved answers and labelled as such |

### Files changed
- New: `backend/data/demo_cache/*.json` (10), `docs/demo/recording-2026-12-11.json`, `docs/demo/recording-2026-12-11-partial.json`, `docs/screenshots/phase9/` (both presets).
- Changed: `README.md`, `Tasks.md`, `scripts/start-demo.ps1`, `backend/scripts/demo_rehearsal.py`, `backend/scripts/verify_ui.py`, `docs/DEMO_SCRIPT.md`, `docs/DECISIONS.md`, `docs/PLAN.md`, `docs/screenshots/demo/` (re-taken).

### How to demo it
1. Round 1: `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1` (add `-Offline` to call no AI provider). Follow `docs/DEMO_SCRIPT.md`, round 1.
2. Round 2: `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Preset round2 -Restart` (the frontend is rebuilt for the other preset). Follow the round 2 section.

### Screenshots
- `docs/screenshots/phase9/round1/` and `docs/screenshots/phase9/round2/` contain:
  - every route in EN/HI/GU at 390 and 1440 px (the landing page also at 360 and 768 px);
  - the language picker;
  - the landing page at A++ on a 360 px phone;
  - `verify_ui_report.json`.
- In round 1, `/impact`, `/eligibility` and `/track` show "Coming soon".
- `docs/screenshots/demo/online/` and `offline/`: each step of the rehearsed story.

### Test results (run 2026-12-11)
| Check | Result |
|---|---|
| Backend `pytest -q` | 172 passed, 4 library warnings |
| Frontend `npm run lint` | no warnings or errors |
| Frontend `npx tsc --noEmit` | no errors |
| Frontend `npm run build` | built for round 1, round 2 and round 1 again (Next.js 15.5.29) |
| Frontend rule tests (`node --test`) | 15 passed |
| Layout audit (`verify_ui.py`), round 1 | 83 screens, 0 problems (corrected 2026-12-17 from "84"; the report file has 83 entries) |
| Layout audit (`verify_ui.py`), round 2 | 83 screens, 0 problems (corrected 2026-12-17 from "84"; the report file has 83 entries) |

Real API calls in this phase:
- 11 Groq answers while recording;
- 4 Groq answers in the online rehearsal;
- 2 Gemini vision attempts that did not answer.

That is about 17 in total. No paid service was used.

### Open issues
- Native review of all Hindi and Gujarati text (interface, checklists, evaluation questions, card labels, Impact page).
- The Gemini key did not answer during Phases 8 and 9 (free-tier quota), so the demo uses Groq first.
- Tesseract has no Hindi/Gujarati language data on the laptop.
- The full profile (Supabase, Sarvam, Supabase login) has only been tested with simulated calls; see `docs/ROUND2_SETUP.md`.
- The branch has not been pushed to GitHub.

## 2026-12-17 · Resume after the pause: review fixes before a push

### What was done
- **Wrong Hindi word removed.** The saved Hindi answer to the ration-card fee question called the Antyodaya category "अत्यधिक" ("excessive") instead of "अंत्योदय". The saved answer was deleted rather than edited by hand. The recording script no longer saves that question by default. Two new tests check that the saved answers match the demo story and that none uses the wrong word. No interface text, checklist, knowledge-base page or test question used the word.
- **Demo script, question 4 (grant).** Now reads: "A Proof of Concept grant under Gujarat's SSIP 2.0 at KPGU; details on request."
- **README honesty pass.** The README now says that speech uses the browser's own features (no speech model of our own), that the test sets were built by the team, and that the app has not yet been tried with real users or on real low-end phones. Two counts were corrected: the layout audit covers 83 screens per preset (not 84) and there are 174 backend tests.
- **Review pack.** `docs/REVIEW_PACK.md` collects the README, the commit list, the changed files, the test results and a check of what a push would make public.
- **Dependency audit.** Patch-level fixes only (next 15.5.31, semver 6.3.2, virtualenv 21.14.13 in the local environment). Advisories that need major upgrades are recorded in `docs/DECISIONS.md`.
- **Server helpers.** `backend/scripts/serve_backend.py`, `build_frontend.py`, `wait_servers.py` and `ports.py` start, build and check the demo without opening new windows.

### Files changed
`backend/data/demo_cache/` (one file removed), `backend/scripts/record_demo_cache.py`, `backend/tests/test_demo_story.py`, `backend/scripts/{serve_backend,build_frontend,wait_servers,ports}.py`, `README.md`, `docs/DEMO_SCRIPT.md`, `docs/DECISIONS.md`, `docs/REVIEW_PACK.md`, `docs/PLAN.md`, `CLAUDE.md`, `frontend/package-lock.json`, `docs/screenshots/demo/online/` and `offline/`.

### How to demo it
Same story as in `docs/DEMO_SCRIPT.md`. Do not tap the Hindi fee chip: offline it now shows the "could not answer" card.

### Test results (run 2026-12-17)
| Check | Result |
|---|---|
| Backend `pytest -q` | 174 passed, 4 library warnings |
| Frontend `npm run lint` | no warnings or errors |
| Frontend `npx tsc --noEmit` | no errors |
| Frontend build | round 2 and round 1 both built (Next.js 15.5.31) |
| Frontend rule tests (`node --test`) | 15 passed |
| Demo rehearsal, offline | all steps passed, 23.6 s machine time, 9 saved answers |
| Demo rehearsal, online (Groq first) | all steps passed, 50.9 s; Groq answered all 4 questions; Gemini vision did not answer, so Tesseract read the card |

Screenshots: `docs/screenshots/demo/online/` and `docs/screenshots/demo/offline/`. Real API calls: 4 Groq answers and 1 Gemini vision attempt (no answer). No paid service was used.

### Open issues
- Advisories that need major upgrades: postcss inside next (next 16), glob under eslint 8 (eslint 9), pillow 13, filelock 4.
- The Hindi fee question can still be mistranslated in a live answer.
- Native review of all Hindi and Gujarati text is still pending.
- The branch has not been pushed to GitHub.
