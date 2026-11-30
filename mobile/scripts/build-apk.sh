#!/usr/bin/env bash
# Builds a debug APK of EXAMORA. Needs Node 18+, JDK 17, Android SDK (present on GitHub's ubuntu runners).
#   bundled mode (default):  API_BASE_URL=https://your-backend.example/api/v1 bash scripts/build-apk.sh
#   remote mode:             CAP_SERVER_URL=https://your-frontend.example   bash scripts/build-apk.sh
set -euo pipefail

if [ -n "${CAP_SERVER_URL:-}" ]; then
  echo "Mode: remote (APK opens ${CAP_SERVER_URL})"
  SERVER_URL="${CAP_SERVER_URL%/}"
  export CAP_SERVER_URL="$SERVER_URL"
  sed "s#__SERVER_URL__#${SERVER_URL}#g" offline.template.html > www/offline.html
else
  echo "Mode: bundled (app is packed into the APK, talks to the API with a login token)"
  API="${API_BASE_URL:-}"; API="${API%/}"
  case "$API" in
    https://*/api/v1) ;;
    *)
      echo "ERROR: set API_BASE_URL to your backend, ending in /api/v1, e.g. https://examora-api.onrender.com/api/v1"
      echo "On GitHub: repo Settings -> Secrets and variables -> Actions -> Variables -> New repository variable."
      exit 1 ;;
  esac
  (cd ../frontend && npm install && VITE_AUTH_MODE=token VITE_API_BASE_URL="$API" npx vite build)
  rm -rf www-app && mkdir www-app && cp -r ../frontend/dist/. www-app/
fi

npm install
[ -d android ] || npx cap add android
npx cap sync android
(cd android && chmod +x gradlew && ./gradlew assembleDebug)
echo "APK ready: mobile/android/app/build/outputs/apk/debug/app-debug.apk"
