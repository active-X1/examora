# EXAMORA Android app (Capacitor shell)

The APK is a thin native shell that opens your **deployed** EXAMORA website. It does not bundle the
React app. This keeps the session + CSRF cookie design (ADR 0002) working exactly as on the web,
because the app talks to the same origin that proxies `/api` to Django, and web updates reach the
app without a rebuild.

## What must exist first
1. **Backend running** (Render or similar) with migrations applied. The repo does not contain migrations yet:
   run `python manage.py makemigrations accounts examinations question_bank subscriptions assessments` and commit them.
2. **Frontend deployed** (Vercel or similar). In `frontend/vercel.json` replace `REPLACE-WITH-RENDER-BACKEND-HOST`
   with your backend host.
3. Backend env: `DJANGO_ALLOWED_HOSTS`, `DJANGO_CORS_ALLOWED_ORIGINS` and `EXAMORA_FRONTEND_URL` set to the frontend address.

## Build the APK with GitHub Actions
1. Repo **Settings → Secrets and variables → Actions → Variables → New repository variable**
   - Name `CAP_SERVER_URL`, value your frontend address, e.g. `https://examora.vercel.app`
2. **Actions → Android APK → Run workflow** (or push a tag such as `v0.1.0`; a tag also attaches the APK to a Release).
3. Download **EXAMORA-APK** from the run, unzip, install `app-debug.apk`.

## Local build
Needs Node 18+, JDK 17, Android SDK:
```
cd mobile
CAP_SERVER_URL=https://your-frontend bash scripts/build-apk.sh
```

## Limits (current)
- Needs internet; offline use is Phase 2 (ADR 0003). A friendly "You're offline" page shows instead of a blank screen.
- Debug build with the default Capacitor icon. Add `@capacitor/assets` and a 1024px icon for a branded one.
- Password-reset emails open in the phone browser, not the app.
- Not Play-Store ready: needs a signed release build, and Google may question a pure website wrapper once the app is public.
