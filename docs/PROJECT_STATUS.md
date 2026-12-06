# Project status

## Current milestone
Phase 1, step 1 — question-bank / practice vertical slice (backend + minimal frontend).

## Written in this step (NOT yet executed anywhere)
- Custom `User` (UUID, email, case-insensitive unique), session+CSRF auth endpoints, subject selection
- Catalogue: Examination (`latest_year` anchor), Season, Subject
- Question bank: structured content blocks, options with one-correct DB constraint, sources with rights status, reviews, append-only audit, editorial workflow services, staff API with per-action permissions
- Access: `AccessRule`, `Entitlement`, `UsageRecord`, fail-closed decisions, transactional allowance
- Practice: sessions, server-side scoring, idempotent answers, ownership checks, revision snapshot
- Frontend: API client with CSRF, auth pages, subject/practice flow (replaces the marketing landing)
- `seed_demo` command, test suites, CI workflow, docs (ADR 0002, access-control, API contracts, test plan)

## Added in step 2 (also NOT yet executed)
Timed CBT: `ExamSession/Question/Answer/Result`, server-owned deadline, lazy auto-submit, idempotent start/submit, ordered answer writes, flags, results and review, exam + result pages, ~14 tests. Also fixed: editing a question's options now updates in place (previously it would have crashed on options referenced by student answers).

## Added in step 3 (also NOT yet executed)
`close_expired_exams` sweeper command; validated bulk import (preview by default, drafts only, all-or-nothing, duplicate detection); bookmarks; attempt history; history list and bookmark button in the UI; ~12 more tests.

## Added in step 4 (also NOT yet executed)
Static review pass (custom AST lint found only minor issues, fixed). Password reset (Django signed tokens, no email enumeration, 1-hour single-use links) with forgot/reset pages and tests. Email uses the console backend until a provider is chosen (`EMAIL_*` env vars).

## Added in step 5 (also NOT yet executed)
Android app. `mobile/`: Capacitor project + `Android APK` GitHub Actions workflow (see `mobile/README.md`). Because the app is served from another origin than the API, it uses token login (ADR 0004): `/auth/native/*` endpoints, DRF `authtoken`, code-based password reset, token revocation on logout and reset, ~13 new tests (`test_native_auth.py`). Frontend: `VITE_AUTH_MODE=token` build switch (bearer header, hash routing, reset-code page); the web build is unchanged. Also refactored password-reset into shared helpers, and a web password reset now signs out mobile tokens too.

## Added in step 6 (NOT yet executed in CI)
Content: `python manage.py seed_content` loads 6 subjects (English, Mathematics, Physics, Chemistry, Biology, Economics) with 60 original practice questions (10 each, years 2026/2025 so they are free). Idempotent, creates no staff accounts. AI-drafted: proof-read before relying on them; the audit trail says so. `seed_demo` now refuses to run without `SEED_STAFF_PASSWORD` unless DEBUG.
AI tutor: `apps/ai_tutor`, `POST /ai/ask/` via OpenRouter with a server-side key. A question can be explained only after the student answered it (practice) or submitted the exam; AI is off while an exam is running; 30 requests/hour; no new database tables. UI: "Ask AI tutor" on practice feedback and exam review, plus an `/ai` page.
Not done: image upload to the AI, answer-quality review of the 60 questions, per-plan AI limits (product decision).

## Added in step 7 (NOT yet executed in CI)
App redesign in the existing theme: welcome slides, home with exam-date countdown, subject picker and setup (question count, topic) for timed exams and practice, results list, tips, profile page (name, exam date, share, privacy, terms, sign out) replacing the old header links. Sign-up has confirm password and a show/hide eye (also on reset). Emailed 6-digit confirmation code (`EmailVerificationCode`, needs migration 0002: run the auto-fix workflow), sent via Brevo's HTTPS API (`shared/brevo_backend.py`). Everything is free for now (`EXAMORA_ALL_FREE`). Android Back goes to the previous screen; on Home, Login and Welcome it asks to press twice to exit. Not done: dark mode, flashcards, full 4-subject mock CBT, reminders, bookmarks list (the API returns no question text), account deletion.

## Verification status — read this
The authoring environment had no network, so Django/DRF/npm packages were never installed. Only Python syntax checks ran. **Migrations were not generated, no test has run, and the frontend has not been type-checked or built.** Expect some first-run fixes. Order: `makemigrations` → `test` → `npm install && npm run typecheck && npm run build`.

## Open decisions (see docs/access-control.md)
Allowance scope/reset and consumption moment; email/phone verification; subject combinations; content rights; Pro benefits; season dates; solo-reviewer policy (relaxed only in development settings).

## Next
1. Run and fix the checks above; commit migrations; add the Render cron job for `close_expired_exams`.
2. Offline answer queue; decide corrected-question scoring policy.
3. Staff admin UI for the editorial queue; decide email verification vs phone sign-up (students may not all use email).
4. Paystack only once merchant setup is done with a parent/guardian.
