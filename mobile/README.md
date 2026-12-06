# EXAMORA Android app (Capacitor)

Two ways to build the APK. **Bundled** is the default and does not need the website.

| | Bundled (default) | Remote |
|---|---|---|
| What the APK contains | The React app itself | A shell that opens your deployed website |
| Login | Token (`/auth/native/*`, ADR 0004) | Session cookie, same as the web |
| Needs | Deployed **backend** | Deployed backend **and** frontend |
| Variable | `API_BASE_URL` | `CAP_SERVER_URL` |
| Updating the app | Rebuild the APK | Redeploy the website |

## Before you build (both modes)
1. Commit the migrations (the repo has none yet): `python manage.py makemigrations accounts examinations question_bank subscriptions assessments`
2. Deploy the backend (Render or similar) and run `migrate`. Set `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`.
3. Bundled mode: add `https://localhost` to `DJANGO_CORS_ALLOWED_ORIGINS` on the backend (the app's WebView origin).
4. Sign-up and password-reset codes need email. Render's free plan blocks SMTP, so set `BREVO_API_KEY` and `DEFAULT_FROM_EMAIL` (a sender verified in Brevo). Then set `EMAIL_VERIFICATION_REQUIRED=true` to make new sign-ups confirm their email. Until then, codes only print in the server log.

## Build with GitHub Actions
1. Repo **Settings → Secrets and variables → Actions → Variables → New repository variable**
   - Bundled: `API_BASE_URL` = `https://your-backend.onrender.com/api/v1`
   - Remote: `CAP_SERVER_URL` = `https://your-frontend.vercel.app` (if set, it wins)
2. **Actions → Android APK → Run workflow** (a tag like `v0.1.0` also attaches the APK to a Release).
3. Download **EXAMORA-APK**, unzip, install `app-debug.apk`.

## Local build
Needs Node 18+, JDK 17, Android SDK:
```
cd mobile
API_BASE_URL=https://your-backend/api/v1 bash scripts/build-apk.sh
```

## Limits (current)
- Needs internet (offline study is Phase 2, ADR 0003). Remote mode shows an "offline" page; bundled mode shows the app's own error messages.
- The build runs `vite build` only; type errors are reported by the normal `CI` workflow, not here.
- Default Capacitor icon; debug build only; not Play-Store ready (needs a signed release build).
- Tokens do not expire on their own and are one per user (see ADR 0004).
