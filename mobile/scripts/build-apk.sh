#!/usr/bin/env bash
# Builds a debug APK of the EXAMORA Android shell.
# Needs: Node 18+, JDK 17, Android SDK (all present on GitHub's ubuntu runners).
set -euo pipefail

if [ -z "${CAP_SERVER_URL:-}" ]; then
  echo "ERROR: CAP_SERVER_URL is not set."
  echo "Set it to your deployed EXAMORA web address (https://...)."
  echo "On GitHub: repo Settings -> Secrets and variables -> Actions -> Variables -> New variable."
  exit 1
fi
SERVER_URL="${CAP_SERVER_URL%/}"

# Offline page needs to know where "Try again" should go.
sed "s#__SERVER_URL__#${SERVER_URL}#g" offline.template.html > www/offline.html

npm install
export CAP_SERVER_URL="$SERVER_URL"
[ -d android ] || npx cap add android
npx cap sync android
(cd android && chmod +x gradlew && ./gradlew assembleDebug)
echo "APK ready: mobile/android/app/build/outputs/apk/debug/app-debug.apk"
