# ADR 0004: Token authentication for the Android app

- Status: Accepted for the Android app; the web app keeps ADR 0002 (session cookie + CSRF).
- Problem: the app is served from `https://localhost` inside the Android WebView and calls the API on another host.
  Those cookies are cross-site, so browsers and WebViews may refuse to store or send them, and JavaScript cannot read the
  API's CSRF cookie to copy it into a header.
- Decision: the app signs in at `/auth/native/*` and receives a DRF token, sent as `Authorization: Token <key>`.
  Native endpoints set no cookie and create no session, so there is nothing for CSRF to attack. Web endpoints are unchanged.
- Revocation: `POST /auth/logout/` deletes the token that made the request; a password reset deletes all of the user's tokens.
- Password reset: the app has no web address to open, so the email carries a code (`uid.token`) that the user pastes into the app.
- Limits: tokens do not expire on their own (only logout and password reset revoke them); one token per user, so signing in
  on a second phone shares it and logging out on one phone signs out both. Move to expiring, per-device tokens before public launch.
- Secure storage: the token is kept in WebView `localStorage`. It is readable by any script running in the app, so keep third-party
  scripts out of the bundle. A hardware-backed store (Android Keystore plugin) is a later hardening step.
- CORS: add `https://localhost` to `DJANGO_CORS_ALLOWED_ORIGINS` on the backend.
