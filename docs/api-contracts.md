# API contracts (implemented slice)

Base `/api/v1/`. Success: `{"data": ..., "meta": {}}`. Error: `{"error": {"code", "message", "fields"}}`. Session cookie auth; unsafe methods need `X-CSRFToken` (get it from `GET /auth/csrf/`). Everything requires login unless noted.

| Method | Path | Notes |
|---|---|---|
| GET | `/health/` | public |
| GET | `/auth/csrf/` | public; sets CSRF cookie |
| POST | `/auth/register/` `{email,password,display_name?}` | public, throttled, logs in; 201 |
| POST | `/auth/login/` `{email,password}` | public, throttled; 401 `INVALID_CREDENTIALS` |
| POST | `/auth/password-reset/` `{email}` | public, throttled; identical response whether or not the email exists |
| POST | `/auth/password-reset/confirm/` `{uid,token,password}` | public; token single-use, 1 hour; 400 `INVALID_RESET_LINK` / `WEAK_PASSWORD` |
| POST | `/auth/logout/` · GET `/auth/me/` | |
| POST | `/auth/native/register/` `{email,password,display_name?}` | Android app; no cookie/CSRF; 201 `{token, user}`, or 201 `{verification_required:true, email}` when `EMAIL_VERIFICATION_REQUIRED=true` (ADR 0004) |
| POST | `/auth/native/login/` `{email,password}` | Android app; `{token, user}`; 401 `INVALID_CREDENTIALS`; 403 `EMAIL_NOT_VERIFIED` (a new code is emailed) |
| POST | `/auth/native/password-reset/` `{email}` | Android app; emails a code; same response whether or not the email exists |
| POST | `/auth/native/password-reset/confirm/` `{code,password}` | Android app; code works once, 1 hour; revokes all tokens |

| POST | `/auth/native/verify-email/` `{email,code}` | Android app; 6-digit code from the sign-up email; `200 {token, user}`; 400 `INVALID_CODE` (wrong, expired, or 5 wrong tries) |
| POST | `/auth/native/resend-code/` `{email}` | Android app; always `200 {sent:true}`; one code per 30 s |
| PATCH | `/auth/me/` `{display_name}` | Change your own name only |
| GET | `/topics/?subject=CODE` | Topics with counts of usable published questions |
| POST | `/ai/ask/` `{message, question_id?, history?[]}` | AI tutor (OpenRouter, server-side key). `200 {reply}`. 403 `QUESTION_NOT_ANSWERED` if `question_id` was not answered/submitted by this user; 403 `AI_PAUSED_DURING_EXAM` while a timed exam runs; 503 `AI_UNAVAILABLE`; throttled 30/hour |

Android app requests send `Authorization: Token <key>` instead of the session cookie; `/auth/logout/` and `/auth/me/` accept either.
| GET | `/examinations/` · `/subjects/?examination=JAMB` | |
| GET/PUT | `/me/subjects/` `{examination, subjects:[codes]}` | only offered subjects |
| GET | `/questions/?subject=&topic=&year=&page=` | **metadata only** (no stem/options) |
| GET | `/questions/{id}/` | content without key/explanation; 403 `PRO_REQUIRED` / `ALLOWANCE_EXHAUSTED` |
| POST | `/practice/sessions/` `{examination,subject,topic?,year?,count≤20}` | 201; 403/404 `NO_QUESTIONS` |
| GET | `/practice/sessions/{id}/` | owner only (others get 404); feedback only for answered items |
| POST | `/practice/sessions/{id}/answers/` `{question_id, option_id}` | 201 first time, 200 identical repeat, 409 `ALREADY_ANSWERED` / `QUESTION_CHANGED`, 422 `INVALID_OPTION` |

Staff (need the named Django permission, not just `is_staff`):

| Method | Path | Permission |
|---|---|---|
| GET/POST | `/admin/questions/` | view / add |
| GET/PATCH | `/admin/questions/{id}/` | view / change (draft only) |
| POST | `.../submit-review/` | change |
| POST | `.../review/` `{decision, answer_key_verified, explanation_reviewed, notes}` | review (author ≠ reviewer unless setting relaxed) |
| POST | `.../publish/` · `.../unpublish/` | publish |

Timed exams (server owns clock, question set and score):

| Method | Path | Notes |
|---|---|---|
| POST | `/exams/sessions/` `{examination,subject,topic?,year?,count≤60}` | duration = questions × `EXAMORA_EXAM_SECONDS_PER_QUESTION` (client cannot set it); 201 new, 200 if a live session already exists (no double allowance spend) |
| GET | `/exams/sessions/{id}/` | owner only; returns `seconds_remaining`, `server_now`; **auto-submits if past deadline**; no keys |
| PATCH | `/exams/sessions/{id}/answers/` `{question_id,option_id,seq}` | answer is changeable until submit; `seq` orders retries (`outcome: "stale"` = server kept a newer answer); 409 `EXAM_EXPIRED` / `EXAM_NOT_IN_PROGRESS` |
| POST | `/exams/sessions/{id}/flag/` `{question_id,flagged}` | |
| POST | `/exams/sessions/{id}/submit/` | idempotent; score computed server-side, client score ignored |
| GET | `/results/{id}/` · `/results/{id}/review/` | only after submission (409 `EXAM_NOT_SUBMITTED`); review reveals key + explanations |

Library and tools:

| Method | Path | Notes |
|---|---|---|
| GET/POST | `/bookmarks/` `{question_id}` | metadata only; published questions only; 201 new / 200 repeat |
| DELETE | `/bookmarks/{question_id}/` | idempotent |
| GET | `/history/` | the caller's last 50 exams and practice sessions |
| POST (staff, add_question) | `/admin/questions/import/` `{rows≤200, dry_run=true}` | rows = admin payload with `source_title`; preview by default; all-or-nothing; imports **drafts only**; exact duplicates skipped |

Ops: `python manage.py close_expired_exams` closes abandoned exams; schedule it every minute (Render cron job).

Not yet built: offline answer queue, payments, email verification.
