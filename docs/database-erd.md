# Initial database domain model

This is a design draft, not a migration-ready final schema. Review names, cardinality, deletion policy and exact constraints before implementation.

## Core ERD
```mermaid
erDiagram
  USER ||--o{ USER_SUBJECT : selects
  SUBJECT ||--o{ USER_SUBJECT : selected_by
  EXAMINATION ||--o{ EXAM_SEASON : has
  EXAMINATION ||--o{ EXAM_SUBJECT : offers
  SUBJECT ||--o{ EXAM_SUBJECT : included_in
  SUBJECT ||--o{ TOPIC : contains
  TOPIC ||--o{ QUESTION : classifies
  QUESTION ||--|{ QUESTION_OPTION : has
  QUESTION ||--o{ QUESTION_REVIEW : reviewed_by
  QUESTION ||--o{ QUESTION_SOURCE_LINK : sourced_from
  QUESTION_SOURCE ||--o{ QUESTION_SOURCE_LINK : documents
  USER ||--o{ PRACTICE_SESSION : starts
  PRACTICE_SESSION ||--|{ SESSION_QUESTION : includes
  SESSION_QUESTION ||--o{ SESSION_ANSWER : answered_as
  USER ||--o{ BOOKMARK : saves
  QUESTION ||--o{ BOOKMARK : bookmarked
  USER ||--o{ ENTITLEMENT : receives
  EXAM_SEASON ||--o{ ENTITLEMENT : scopes
  USER ||--o{ PAYMENT : makes
  PAYMENT ||--o{ PAYMENT_EVENT : records
```

## Initial entities and important fields

### Identity and preferences
- **User:** UUID primary key, normalized unique email or phone (depending on confirmed identity policy), password hash, is_active, is_staff, created_at, updated_at.
- **UserProfile:** user one-to-one, display_name, avatar reference, timezone, selected examination.
- **UserSubject:** user, subject, is_favourite, created_at. Unique `(user, subject)`.

Use a custom Django user model before the first production migration. Decide email/phone verification policy before implementing registration.

### Examination catalogue
- **Examination:** code, name, active flag.
- **ExaminationSeason:** examination, code/name, starts_at, ends_at, status. Unique season code within examination.
- **Subject:** code, name, active flag.
- **ExaminationSubject:** examination, subject, active flag. Unique `(examination, subject)`.

### Question bank
- **Topic:** subject, parent nullable, name, slug, ordering.
- **Question:** subject, topic, year, difficulty, question_type, stem structured content, status, correct_option relation (or equivalent protected key), explanation, created_by, published_at, revision number.
- **QuestionOption:** question, stable option key, structured content, display order. Unique `(question, key)` and `(question, display_order)`.
- **Passage/Stimulus:** reusable content block; link multiple questions through an explicit relation.
- **QuestionAsset:** question or stimulus, storage key, media type, alt text, checksum.
- **QuestionSource:** title, organization, source URL/reference, publication date, rights status, licence evidence, verification status.
- **QuestionReview:** question, reviewer, review type, decision, notes, reviewed_at.
- **EditorialAudit:** append-only actor/action/object/version/timestamp record.

Question stem and option content should support structured rich content (paragraphs, formulas, tables and asset references), not arbitrary unsafe HTML. Correct answers must never be serialized by the public question serializer before permitted review.

### Assessment
- **AssessmentTemplate:** examination, season, subject selection, duration, question-selection policy and version.
- **PracticeSession:** owner, status, started_at, completed_at.
- **ExamSession:** owner, template, status, started_at, expires_at, submitted_at, idempotency key.
- **SessionQuestion:** session, question, position, flagged state. Unique `(session, position)` and `(session, question)`.
- **SessionAnswer:** session question, selected option, answered_at, revision. Enforce one current answer per session question or maintain revisions separately.
- **ExamResult:** session, server-calculated score, total, percentage, scoring version, calculated_at. One result per submitted session.

### Access, subscription and payments
- **AccessRule:** examination/season/year scope, access tier, free unique-question limit, effective dates, enabled flag, policy version.
- **SubscriptionPlan:** code, currency, amount in minor units, duration/season policy, benefits JSON with validated schema, active flag.
- **Subscription:** user, plan, season, status, starts_at, expires_at.
- **Entitlement:** user, entitlement type, scope, starts_at, expires_at, status, source subscription/payment. Never reduce this to a permanent `is_pro` boolean.
- **UsageRecord:** user, subject, year, question, policy scope, first_attempted_at. Unique constraint must match the approved allowance rule, e.g. `(user, subject, year, policy_period, question)`.
- **Payment:** user, reference, provider, amount_minor, currency, status, plan/season snapshot, created_at, verified_at.
- **PaymentEvent:** provider event ID, payment, event type, payload digest, received_at, processed_at. Unique provider event ID.

### Future domains
AI conversations/messages/usage; curriculum versions and topic progress; notes/bookmarks; challenges and append-only point ledger; feed posts and source verification; licensed literature editions; notification preferences/deliveries; offline package versions and sync operations.

## Invariants to enforce
- Published questions have approved review state and documented rights status.
- A question option belongs to exactly one question.
- Question IDs and option IDs are stable across revisions; preserve editorial history.
- Session ownership is checked on every read/write.
- A submitted exam session cannot be mutated.
- One submission creates at most one result.
- Scores are calculated from server-held answer keys and a versioned scoring policy.
- Free usage is unique-question based and enforced transactionally.
- Entitlements have explicit scope, start and expiry.
- Money is stored as integer minor units, never floating point.
- Payment events and point transactions are append-only/idempotent where applicable.

## Indexing candidates
- Question: `(subject_id, year, status)`, `(topic_id, status)`.
- Session: `(user_id, status, started_at)`, `(expires_at, status)`.
- SessionQuestion: unique `(session_id, position)`.
- UsageRecord: unique index matching the confirmed free-allowance scope.
- Entitlement: `(user_id, status, starts_at, expires_at)`.
- Feed (future): `(status, published_at)`.
