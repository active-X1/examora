# Access control and freemium policy

## Principles
All access decisions are backend-enforced (`apps/subscriptions/access.py`). The UI never decides. Restricted content is never returned and hidden client-side. The system **fails closed**: no matching rule, no `latest_year`, or no entitlement means Pro-only.

## Policy as data
`AccessRule(examination, years_back_min, years_back_max, tier, free_question_limit)`, relative to `Examination.latest_year` (0 = latest year). Proposed initial rules (**unconfirmed**):

| years back | meaning (2026 anchor) | tier |
|---|---|---|
| 0–1 | 2026, 2025 | free |
| 2 | 2024 | limited — 20 unique questions per subject |
| 3+ | 2023 and older | pro |

Rolling forward = change `latest_year`; no code change (tested).

## Decisions made so the slice could be built (please confirm or change)
1. **Allowance scope:** per user + subject + year; **no reset** by season in v1 (`UsageRecord` unique on `(user, question)`, counted by `(user, subject, year)`).
2. **When it is consumed:** when a limited-year question is first *served* (practice session start, or first single-question read), not when answered — otherwise a student could read unlimited questions without answering. Reopening or refreshing never consumes again. Trade-off: a 10-question session spends up to 10.
3. **Pro** unlocks every year for the entitlement's examination while `starts_at <= now < expires_at` and status is active. Wrong-examination, expired and future entitlements do not unlock.
4. Entitlements are created manually (admin) until the Paystack milestone.

## Decision sequence
authenticate → published and rights-cleared → active entitlement? allow → rule for year → free: allow; limited: lock user row, already-used? allow, else under limit? record usage and allow, else `ALLOWANCE_EXHAUSTED`; pro/none: `PRO_REQUIRED`.

## Tests
`apps/subscriptions/tests.py` and `apps/assessments/tests.py` cover free/limited/pro, refresh not double-counting, per-user isolation, expired/future entitlements, fail-closed, roll-forward, unpublished/uncleared content, and metadata-only listing. A true concurrency test needs PostgreSQL (SQLite ignores row locks) — still TODO.
