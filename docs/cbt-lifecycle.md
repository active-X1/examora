# CBT session lifecycle

## State model
```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> InProgress: start accepted
  InProgress --> Submitted: student submits
  InProgress --> Submitted: server expiry / auto-submit
  InProgress --> Abandoned: policy timeout or cancellation
  Submitted --> Reviewed: result and review available
  Submitted --> [*]
  Reviewed --> [*]
  Abandoned --> [*]
```

Only `InProgress` accepts answer changes and flags. `Submitted`, `Reviewed` and `Abandoned` are terminal for answer mutation.

## Start
1. Authenticate the student.
2. Validate examination, season, subject and access entitlement.
3. Select eligible, published, rights-cleared questions server-side.
4. Create session and immutable ordered `SessionQuestion` records in a transaction.
5. Set `started_at` and `expires_at` using server time.
6. Return the question payload without correct answer, explanation or editorial-only fields.

## Save answer / flag
- Verify session ownership and `InProgress` state.
- Validate that the question belongs to this session.
- Validate selected option belongs to that question.
- Use a client-generated idempotency key for retryable writes.
- Save transactionally; repeated identical request must not duplicate state.
- Client timestamps are diagnostic only.

## Submit
- Lock the session row transactionally.
- If already submitted, return the existing result (idempotent behavior).
- Compare server time to `expires_at`; expired sessions are submitted by server policy.
- Score against the server-held verified key and the session's scoring version.
- Persist one result and mark session submitted atomically.
- Never accept a client-supplied score, total, correct answer or finish time.

## Review
Only after submission, return selected answer, verified correct answer, explanation, and review status. Ensure the review endpoint also checks ownership and permitted content access.

## Recovery and network interruption
- Fetch current session state after reconnect or refresh.
- Persist server-acknowledged answer state.
- Retry writes with the same idempotency key.
- Do not let local time extend a session.
- Show connection/sync status to the student.
- A conflict response should identify authoritative server state; do not silently overwrite it.

## Edge cases to test
- Duplicate start/submit requests.
- Two answer writes racing for the same item.
- Refresh during active exam.
- Network loss before/after answer acknowledgement.
- Expiry while a request is in flight.
- Submit at the expiry boundary.
- Attempt to mutate a submitted session.
- Cross-user session ID access.
- Question removed or corrected after a session starts (session snapshot/version policy required).


## Implemented in v1 (see `apps/assessments/exam_services.py`)
States: `in_progress` → `submitted` (terminal). `created`, `abandoned`, `reviewed` are deferred.
- **Clock:** `expires_at` is set from server time; the client only displays a countdown derived from `seconds_remaining`.
- **Expiry:** enforced lazily — any read, or a late answer, past the deadline closes the exam (`auto_submitted=true`, `submitted_at` capped at `expires_at`); answers after the deadline get 409. A scheduled sweeper is still needed so abandoned exams close without a visit.
- **Idempotency:** duplicate start reuses the live session; submit returns the single stored result (`ExamResult` is one-to-one); answers use a client `seq` so delayed retries cannot overwrite newer choices.
- **Scoring:** computed from the verified key at submit; `scoring_version` recorded. *Open policy:* if a question is corrected after an exam starts, it is currently scored against the current key.
- **Review** is available only after submission.
