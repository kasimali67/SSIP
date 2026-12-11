# SSIP GovTech Milestone Tracker

Ticked only where the repository shows it is true (checked 2026-12-11). The detailed plan is in docs/PLAN.md and the history in docs/SSIP_PROGRESS_LOG.md.

## Phase 1: PoC with Civic UI & Adapters (Local Sandbox)
- [x] Task 1.1: Copy backend and frontend files from Claude's unzipped folder
- [x] Task 1.2: Install backend requirements (`pyjwt[crypto]`, `rapidfuzz`, etc.)
- [ ] Task 1.3: Apply guarded migration (`to_regclass('auth.users')`) and run `alembic upgrade head` (the guarded migration exists; it has not been run against a Supabase database yet, because the demo profile uses SQLite)
- [x] Task 1.4: Run verification tests (`pytest tests/test_verification.py -v`) (part of the 172 backend tests, passing 2026-12-11)
- [x] Task 1.5: Verify Next.js frontend with civic theme, Mukta fonts, and sandbox personas (approved "premium civic" theme; layout audit `backend/scripts/verify_ui.py`, 0 problems on 2026-12-11)
- [ ] Task 1.6: Freeze Stage 1 PoC branch (`stage1-poc`) to GitHub (not pushed)

## Phase 2: Final Prototype (Playwright & Cloud Readiness)
- [x] Task 2.1: Implement Playwright form submission service (`submission.py`) (fills the localhost mock portal only)
- [ ] Task 2.2: Connect verification success state to Playwright runner (the backend endpoint exists; the citizen screens do not call it)
- [ ] Task 2.3: Connect Supabase Cloud database and deploy to Vercel/Render (full profile built and tested with simulated calls; not connected or deployed)
