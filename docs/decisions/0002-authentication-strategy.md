# ADR 0002: Authentication strategy

- Status: **Accepted for the MVP** (assumption — confirm before launch)
- Context: React PWA + Django API, deployed as Vercel (frontend) and Render (API).
- Decision: Django **session cookie** (`HttpOnly`, `Secure` in production, `SameSite=Lax`) with DRF `SessionAuthentication` and **CSRF protection**. The browser always talks to its **own origin**: in development Vite proxies `/api` to Django; in production Vercel `rewrites` forward `/api/*` to Render (`frontend/vercel.json`). That keeps cookies first-party, so no `SameSite=None` and no tokens in JavaScript storage.
- Login and register also require a CSRF token (blocks login-CSRF). Failed logins return one generic message. Auth endpoints are throttled (`auth` scope).
- Consequences: sessions are revocable server-side; staff and students share one mechanism. Native/mobile clients later would need a token flow (a new ADR). Email/phone verification and password reset are **not built yet** (open product decision).
