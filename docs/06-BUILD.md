# 06 — Build & Release Instructions

## 1. Prerequisites
| Tool | Version |
|---|---|
| JDK | 17 (Temurin recommended) |
| Android SDK | platform 35, build-tools 35.0.0 |
| Gradle | 8.10.2 (wrapper properties provided; run `gradle wrapper` once to generate the wrapper JAR, or use the `gradle/actions/setup-gradle` CI action) |

## 2. Engine-only build & tests (no Android SDK required)
```bash
cd android
gradle :core:analysis:test :core:common:test -PenableAndroid=false --no-daemon
```

## 3. Full app build
```bash
cd android
# one-time: point Gradle at your SDK
echo "sdk.dir=/path/to/android-sdk" > local.properties
gradle :app:assembleDebug
# → app/build/outputs/apk/debug/app-debug.apk
```

## 4. Signed release APK
Release signing reads environment variables — never committed:
```bash
# generate your production keystore (replace everything)
keytool -genkeypair -v -keystore chartpulse.keystore -alias chartpulse-release \
  -keyalg RSA -keysize 2048 -validity 10000

export CP_KEYSTORE_PATH=/absolute/path/chartpulse.keystore
export CP_KEYSTORE_PASSWORD='***'
export CP_KEY_ALIAS=chartpulse-release
export CP_KEY_PASSWORD='***'

gradle :app:assembleRelease
# → app/build/outputs/apk/release/app-release.apk  (R8-minified, signed v1+v2)
```
Verify the signature:
```bash
$ANDROID_HOME/build-tools/35.0.0/apksigner verify --print-certs app-release.apk
sha256sum app-release.apk   # record the checksum for distribution
```
The `release` GitHub Actions workflow reproduces exactly this from the
`CP_KEYSTORE_BASE64` / `CP_KEYSTORE_PASSWORD` / `CP_KEY_ALIAS` /
`CP_KEY_PASSWORD` secrets and uploads checksums.

> **Demo keystore notice:** the APKs shipped in this delivery
> (`apk/ChartPulseAI-v1.1.0-release-signed.apk`) were signed with a demo
> keystore created for this build (alias `chartpulse-release`,
> password `cp-demo-signing-2026`). Fine for evaluation; PRODUCTION releases
> must use a private keystore whose secret never leaves your secret manager.

## 5. Backend
```bash
cd backend
pip install -r requirements.txt

# required environment (never hardcoded)
export CP_JWT_SECRET="$(openssl rand -hex 32)"
export CP_DATABASE_URL="postgresql+psycopg://user:pass@host/db"   # or sqlite for dev
# optional provider keys (server-side AI proxy)
export CP_OPENAI_API_KEY=... CP_ANTHROPIC_API_KEY=... CP_GEMINI_API_KEY=...

# optional: FCM push (v1.1) — service account JSON inline or as a file path;
# never committed. Without it, push stays honestly "fcm_disabled".
# export CP_FCM_SERVICE_ACCOUNT_JSON='{"project_id":...,"client_email":...,"private_key":...}'
# export CP_FCM_SERVICE_ACCOUNT_FILE=/secure/path/sa.json

alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
# docs at /docs (non-production environments only)
```

## 6. Configuration reference (env / DataStore)
- Android settings live in Profile (theme, AI provider + model + base URL,
  BYOK keys, backend proxy URL, notification policy).
- Backend: all `CP_*` variables documented in `backend/app/core/config.py`
  (database, JWT, rate limits, AI providers/timeouts, scanner caps, FCM flag).

## 7. Verification checklist performed on this delivery
- [x] Engine tests pass on JVM (`-PenableAndroid=false`)
- [x] `:app:assembleDebug` succeeds → installable debug APK (aapt badging verified)
- [x] `:app:assembleRelease` succeeds → signed APK (apksigner verified)
- [x] Package ids correct: `com.devcode940.chartpulse` (release), `.debug` suffix on debug
- [x] minSdk 26 / targetSdk 35; INTERNET, POST_NOTIFICATIONS (runtime), CAMERA (optional) only
- [x] Backend tests + Alembic upgrade/downgrade/upgrade verified
- [x] No secrets, no TODOs, no placeholder screens presented as features (docs/09 status matrix is honest)

## 8. Installing the APK
```bash
adb install -r apk/ChartPulseAI-v1.1.0-release-signed.apk   # or the -debug variant
```
On-device first run: grant POST_NOTIFICATIONS when prompted (alerts), add an AI key in Profile for narratives (optional — deterministic analysis works without it).
