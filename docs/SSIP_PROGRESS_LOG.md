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
