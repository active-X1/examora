# Test plan (core workflows)

| Area | Covered now | Still to add |
|---|---|---|
| Auth | register/login/logout, CSRF, generic login error, no staff mass-assignment | throttling, password reset |
| Answer-key secrecy | student question/session payloads contain no key/explanation | exam-mode payloads |
| Permissions | student/staff-without-perm denied; author cannot publish | audit of every admin endpoint |
| Editorial | full workflow, rights gate, review gate, revision bump, audit append-only | bulk import |
| Access | free/limited/pro, entitlements, fail-closed | concurrent first access (PostgreSQL) |
| Practice | scoring, idempotency, ownership, stale revision | — |
| CBT timed exam | start, duplicate start, stale retries, expiry/auto-submit, idempotent submit, review gating, ownership, access rules | sweeper, concurrent submit (PostgreSQL), device-clock tampering UI test |
| Frontend | none yet | auth, practice flow, a11y checks |

Run: `python manage.py test` (settings via `DJANGO_SETTINGS_MODULE=config.settings.test`).
