# EXAMORA architecture (Phase 0 draft)

## Architectural direction
Use a modular monolith: one Django application with domain-focused apps and clear internal service boundaries. The React PWA consumes a versioned REST API. PostgreSQL is authoritative for users, content, assessment state, payments, and entitlements. Redis is used for cache and asynchronous coordination, not as the source of truth.

## System context
```mermaid
flowchart LR
  Student[Student browser / PWA] --> Web[React + TypeScript]
  Web --> API[Django REST API]
  Admin[Editorial staff] --> Web
  API --> DB[(PostgreSQL)]
  API --> Cache[(Redis)]
  API --> Worker[Celery workers]
  Worker --> DB
  Worker --> AI[AI provider adapter]
  API --> Paystack[Paystack checkout / verification]
  Web --> SW[Service worker + IndexedDB]
```

## Responsibilities
- **Frontend:** presentation, accessible interaction, client-side form feedback, offline cache and queued user-owned changes.
- **Backend API:** authentication, authorization, validation, business rules, content filtering, scoring, entitlement decisions.
- **PostgreSQL:** durable records and transactional invariants.
- **Redis/Celery:** scheduled tasks, notifications, package preparation, and other retryable background work.
- **Object storage:** licensed media assets and downloadable offline packages.
- **External providers:** Paystack and AI providers through replaceable adapters.

## Backend module boundaries
- `accounts`: identity, profile, authentication and sessions.
- `examinations`: examinations, seasons and subjects.
- `question_bank`: topics, questions, options, passages, provenance and editorial review.
- `assessments`: practice sessions, timed sessions, answers, results and scoring.
- `subscriptions` / `payments`: plans, entitlements, payment records and provider events.
- Later modules: `ai_tutor`, `curriculum`, `learning`, `notes`, `feed`, `novels`, `gamification`, `offline_sync`.

Create apps when a milestone needs them; do not generate empty apps for every future feature.

## Key trust boundaries
1. Browser input is untrusted, including client clocks, scores, payment callbacks, local storage and offline sync payloads.
2. Correct answers are server-side data and must be excluded from timed question payloads.
3. Staff authorization is enforced in backend permissions and audited.
4. Payment activation depends on verified provider evidence, not the redirect page.
5. AI output is educational assistance, never the authoritative answer key or official content source.

## Deployment shape
- Frontend: Vercel or equivalent static hosting.
- Backend: Render or equivalent Python hosting.
- Managed PostgreSQL and Redis.
- S3-compatible object storage.
- HTTPS, managed secrets, backups and restore tests.
