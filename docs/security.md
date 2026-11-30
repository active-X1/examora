# Security baseline

- Use Django's password hashers; never store plaintext passwords.
- Select and document cookie/session or token strategy before auth implementation.
- If cookie authentication is used, configure CSRF protection and secure cookie attributes.
- Enforce object-level authorization and role permissions on the backend.
- Restrict CORS to known frontend origins.
- Validate uploads by size, type, content and storage policy; do not trust filenames.
- Rate-limit login, password reset, AI, search and sensitive mutations.
- Protect against IDOR, SQL injection, XSS, CSRF, brute force, replay and mass assignment.
- Keep all provider secrets server-side; never use secret values in `VITE_` variables.
- Redact credentials, tokens, payment data and unnecessary personal information from logs.
- Use HTTPS in production, managed secrets, dependency review and database backups.
- Test backup restoration, not merely backup creation.
- Provide account export/deletion and define retention rules.
- Audit privileged actions and answer-key changes.

## Payment safety
A browser redirect is not proof of payment. Validate webhook signatures, independently verify transactions with the provider, check reference/amount/currency/plan/season, and process events idempotently.

## Minor-owned product operations
Merchant onboarding, legal/financial arrangements and payment-provider requirements must be completed with a parent/guardian wherever required. Do not bypass age, identity or provider checks.
