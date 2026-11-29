# 08 — Release Notes

## v1.1.0 (2026-11-29) — research power tools
- **Backtesting screen**: 4 causal signal sources (EMA cross, RSI reversion,
  candlestick patterns, chart patterns incl. harmonics) over real provider
  history; equity curve, full metrics (win rate, PF, expectancy, MFE/MAE,
  drawdown), per-tag stats, trades list, mandatory disclaimer. Strict
  no-look-ahead: signals at bar close, next-open fills, costs applied.
- **Harmonic patterns**: Gartley, Bat, Butterfly, Crab — canonical XABCD
  ratio windows, transparent evidence, full lifecycle; verified by
  constructed-geometry tests (distorted ratios match nothing).
- **Ichimoku overlay** (displacement-correct Tenkan/Kijun/Spans/Chikou) and
  **Fibonacci extension + channel drawing tools** on the chart.
- **Live kline streaming**: Binance public WebSocket, auto-reconnect with
  exponential backoff, LIVE badge; honest fallback to labeled REST freshness.
- **FCM push via backend**: device-token registration API (user-scoped,
  idempotent), HTTP v1 dispatch with cached RS256 OAuth, honest per-device
  statuses; Alembic migration 0003 (existence-guarded, reversible).
- Verification: engine tests 84/84 · backend tests 49/49 · migrations
  up→down→up · debug + R8-signed release APKs verified via aapt2/apksigner
  (docs/07). versionCode 3, versionName 1.1.0.

## v1.0.1 (2026-11-29) — ChartPulse AI rebrand
- Product renamed to **ChartPulse AI**; `applicationId` is now exactly
  **`com.devcode940.chartpulse`** (debug builds append `.debug`). Note: this is
  a new package id — it installs alongside (not over) any v1.0.0 build.
- Code namespaces moved from `com.aichart.*` to `com.devcode940.chartpulse.*`;
  deep-link scheme `chartpulse://chart`; Room database class
  `ChartPulseDatabase` (schema content unchanged); storage/notification/worker
  ids rebranded; backend env prefix `CP_*`.
- Full re-verification executed after the rename: engine tests 70/70, backend
  tests 38/38, Alembic up→down→up, `assembleDebug` + R8-minified signed
  `assembleRelease`, `aapt2` badging + `apksigner` verified (docs/07 §4).
- Fresh release keystore: alias `chartpulse-release` (demo secret documented in
  docs/06 §4 — rotate for production).
- No functional changes to the analysis engine, patterns, backtester or
  backend contract versus v1.0.0.

## v1.0.0 (2026-11-29) — initial delivery

## Highlights
- Native Android app (Kotlin, Jetpack Compose, Material 3, Hilt, Room, Retrofit/OkHttp,
  WorkManager) with a fully interactive Canvas chart engine.
- Deterministic analysis engine in pure Kotlin (:core:analysis): 9 indicators
  families, swing/structure/S&R analytics, 17 candlestick patterns, chart
  patterns with full lifecycle and transparent scoring, multi-timeframe
  alignment (higher-timeframe dominant), scenario construction, and a strict
  no-look-ahead backtester (fees/spread/slippage, MFE/MAE, walk-forward).
- Real market data out of the box: Binance public REST (keyless crypto
  coverage) plus a BYOK Twelve Data adapter for forex/stocks/indices/ETFs/
  commodities. Data quality pipeline and honest freshness badges.
- AI layer: OpenAI-compatible / Gemini / Anthropic clients, BYOK stored in the
  Android Keystore (AES-256-GCM), optional backend proxy — every AI output
  schema-validated and numeric-grounding-checked before display.
- Chart-image analyzer with IMAGE-DERIVED labeling and honest limitations.
- Scanner (full engine per symbol, paced to respect provider limits),
  watchlists (multiple, favorites, notes, JSON export), alerts (5 condition
  types, cooldown duplicate protection, history), analysis history with full
  provenance, profile/settings.
- FastAPI + PostgreSQL backend: auth, AI proxy with server-side keys and the
  4-gate trust boundary, alerts scheduler, watchlist/history sync, usage
  metering, rate limiting; Alembic migrations.
- CI: engine JVM tests (SDK-free), full Android build, signed release with
  signature verification + checksums; backend tests + migration check.

## Verified artifacts (v1.1.0, this delivery)
| Artifact | Size | SHA-256 |
|---|---|---|
| `apk/ChartPulseAI-v1.1.0-debug.apk` | 19,328,987 B | `f8d4440d063ac7dbfaa616d0918712ff61245aa9b92d67f96820dab8ebaa2605` |
| `apk/ChartPulseAI-v1.1.0-release-signed.apk` (R8, signed v2) | 1,819,481 B | `84284e217fe5db1be3200c12d9c0307f926a158bb0f1554aadaa64b2dbf72fbd` |

`applicationId` `com.devcode940.chartpulse` · versionCode 3 · versionName 1.1.0
· label "ChartPulse AI" (all confirmed via `aapt2 dump badging`); release
signature verified via `apksigner` (v2 scheme; cert CN=ChartPulse AI,
OU=devcode940).

## Known limitations (honest, by design)
- The release keystore is a demo keystore created for this delivery — rotate
  for production (docs/06 §4).
- Background alert checks are ≥15 min by Android policy; the UI says so.
- Forex/stocks/indices require a Twelve Data API key (plan features vary);
  crypto works keylessly.
- On-device instrumented tests and live-provider soak tests require hardware/
  credentials not present in the build environment (docs/07 §5).
- Analysis is informational only — not financial advice. AI narratives are
  explanations of computed evidence, not signals.
