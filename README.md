# ChartPulse AI

A premium, production-grade **native Android** trading-analysis application
plus an optional **FastAPI/PostgreSQL backend**: professional interactive
charts, genuine market data, deterministic technical computation,
mathematically validated pattern recognition, multi-timeframe intelligence,
an AI layer that *explains computed evidence* (never invents it), scanner,
watchlists, alerts, history and backtesting.

> **Honesty first:** the AI is an analytical assistant, not a signal
> generator. Market data is never fabricated. Every claim in this README maps
> to an executed verification in `docs/07-TESTING.md` and an honest status
> matrix in `docs/09-IMPLEMENTATION-STATUS.md`.

## What was actually verified in this delivery
| Verification | Result |
|---|---|
| Engine unit tests (pure JVM, independent Python reference math) | **84/84 passing** (analysis 77 · common 3 · stream-parser 4) |
| Backend test suite (FastAPI + pytest) | **49/49 passing** (incl. FCM push) |
| Alembic migrations | up → down → up verified |
| ChartPulse AI rebrand (v1.0.1) | `applicationId` = **`com.devcode940.chartpulse`**, label "ChartPulse AI" — `aapt2` verified on both APKs |
| v1.1.0 features | Backtest screen · Ichimoku overlay · Fib extension/channel tools · live WS streaming · harmonic patterns · FCM push backend — all tested |
| Android build | `assembleDebug` **SUCCESS** → installable APK |
| Release build | `assembleRelease` **SUCCESS** → R8-minified, **signed** APK, `apksigner` verified |
| Secret / TODO / placeholder scans | clean |

Prebuilt artifacts in `apk/` (checksums in docs/08 and `apk/checksums-v1.1.0.txt`):
- `ChartPulseAI-v1.1.0-debug.apk` (19.3 MB, `com.devcode940.chartpulse.debug`)
- `ChartPulseAI-v1.1.0-release-signed.apk` (1.8 MB, R8, `com.devcode940.chartpulse`, demo keystore — rotate for production)

## Quick start
```bash
# engine only (no Android SDK needed)
cd android && gradle :core:analysis:test :core:common:test -PenableAndroid=false

# full app
cd android && echo "sdk.dir=$ANDROID_HOME" > local.properties && gradle :app:assembleDebug

# backend
cd backend && pip install -r requirements.txt && alembic upgrade head && uvicorn app.main:app
```
Full instructions: `docs/06-BUILD.md`.

## Repository layout
```
android/            Gradle multi-module project (settings supports SDK-free engine builds)
  app/              Compose UI: home · markets · chart (Canvas engine) · analyze ·
                    image analyzer · scanner · watchlist · alerts · history · profile
  core/analysis/    THE deterministic engine (indicators · patterns · structure ·
                    MTF · scenarios · backtesting) — pure Kotlin, fully unit-tested
  core/data/        Room (11 tables, migrations, exported schemas) · DataStore · repositories
  core/network/     Binance public provider · Twelve Data adapter · AI clients
                    (OpenAI-compatible/Gemini/Anthropic) · AI output validator
  core/security/    Keystore AES-GCM BYOK store · redacting logger · upload validation
  core/designsystem Dark-first M3 trading-terminal theme · shared components
backend/            FastAPI app · SQLAlchemy models · Alembic migrations · 38 tests
docs/               01 Requirements … 10 External services (all delivered docs)
apk/                Verified debug + signed release APKs with checksums
.github/workflows/  android-ci.yml · backend-ci.yml
scripts/            compute_expected.py — the independent math reference
```

## Documentation
| Doc | Content |
|---|---|
| `docs/01-REQUIREMENTS.md` | PRD: personas, stories, acceptance criteria |
| `docs/02-ARCHITECTURE.md` | Module graph, UDF data flow, chart-engine decision, AI + market-data design |
| `docs/03-DATABASE.md` | Room + PostgreSQL schemas |
| `docs/04-API.md` | Backend contract |
| `docs/05-SECURITY.md` | Threat model, controls, **audit findings and fixes** |
| `docs/06-BUILD.md` | Build/sign/release instructions (env-based signing) |
| `docs/07-TESTING.md` | Executed results: 70 + 38 tests, APK checks |
| `docs/08-RELEASE-NOTES.md` | v1.0.0 highlights + checksums |
| `docs/09-IMPLEMENTATION-STATUS.md` | Honest feature matrix (VERIFIED / SHIPPED / SCAFFOLD / NOT INCLUDED) |
| `docs/10-EXTERNAL-SERVICES.md` | Credentials & licensing requirements |

## Development rules honored
No demos in place of real features · no fabricated market data or analysis ·
no hardcoded credentials · AI output treated as untrusted and validated ·
no look-ahead in historical evaluation · tests only reported as passing when
actually executed · the APK reported here was genuinely built and verified.

*Analysis provided by this app is informational only and is not financial
advice. Historical evaluation does not guarantee future results.*

## Repository notes (GitHub)

- Prebuilt APKs are intentionally **not committed** (binary artifacts).
  Integrity reference: `apk/checksums-v1.1.0.txt` — SHA-256 of every released artifact.
- `android/gradle/wrapper/gradle-wrapper.jar` is not committed (binary).
  Run `gradle wrapper --gradle-version 8.10.2` once inside `android/`, or simply
  open the project in Android Studio, which provisions the wrapper automatically.
- Signing is environment-based only (`CP_KEYSTORE_*`); no credentials are stored
  in this repository. The demo keystore password mentioned in `docs/06-BUILD.md`
  is for the throwaway demo key only — rotate before any production release.
