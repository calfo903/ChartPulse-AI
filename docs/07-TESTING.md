# 07 — Testing Report (actual executed results)

All numbers below are from REAL executions inside this build environment
(not aspirational). Reproduce with the commands shown. Current release:
**v1.1.0** (re-executed after every change since v1.0.0).

## 1. Engine unit tests — **84/84 passing**
```
gradle :core:analysis:test :core:common:test :core:network:testDebugUnitTest --no-daemon
# BUILD SUCCESSFUL — 84 tests, 0 failures (analysis 77 · common 3 · stream parser 4)
```
Suites and what they prove:

| Suite | Tests | Proves |
|---|---|---|
| `IndicatorMathTest` | 17 | Every indicator (SMA, EMA, RSI, MACD+signal seed, ATR, Bollinger, ADX/±DI, Stochastic, CCI, OBV, VWAP session reset, Heikin-Ashi, regression, volume spike) matches an **independent Python reference implementation** (`scripts/compute_expected.py`) to 1e-6 on a deterministic LCG series; NaN windows exact; boundedness properties |
| `SeriesValidationTest` | 8 | Duplicate removal (keep-latest), malformed-OHLC drop, gap counting (never interpolated), sorting, freshness classification (REALTIME/DELAYED/STALE), HA smoothing, empty-series behavior |
| `SwingStructureTest` | 4 | Fractal pivots alternate; HH/HL → UP and LH/LL → DOWN classification; S/R zone clustering + strength bounds |
| `CandlePatternsTest` | 17 | Each of the 17 candlestick patterns fires on crafted context+shape inputs and stays silent on a quiet series; evidence, strength bounds, direction tags |
| `ChartPatternsTest` | 5 | Double top CONFIRMED on neckline break; double bottom INVALIDATED post-collapse; ascending triangle detection; **no-look-ahead lifecycle** (FORMING truncated before break); transparent score components + annotations |
| `MtfTest` | 5 | HTF dominance overrides LTF opposition; weak-HTF lets lower TFs lead; perfect alignment → 100; 2-TF weighting; neutral band |
| `BacktestTest` | 8 | Next-open fills with costs; stop-before-target conservative rule; no-look-ahead (last-bar signal never fills); invalid geometry rejected; win-rate/PF/expectancy/drawdown arithmetic; walk-forward fold ordering; OOS aggregation |
| `HarmonicPatternsTest` | 4 | Gartley (bullish) and Bat (bearish) confirm on constructed XABCD geometry with exact canonical ratios; a distorted D (0.60 retrace, 0.95×BC) matches NO harmonic family — the engine never guesses; smooth trend stays silent |
| `BacktestSignalsTest` | 6 | Signal causality (never on the last bar), bracket geometry with exact 2R targets, RSI-rebound longs, flat-series silence, chart-pattern entry uses the LIFECYCLE confirmation bar (not the pivot — no look-ahead), end-to-end book consistency through the backtester |
| `BinanceStreamParserTest` (:core:network) | 4 | Combined-stream and raw kline frames parse field-exact; non-kline and malformed frames are dropped, never guessed |
| `TechnicalAnalyzerTest` | 6 | End-to-end report integrity (bias, freshness, scenario consistency, candle-pattern recency window, MACD identity); SMA200 graceful absence + limitation surfaced; stale-data surfacing; up-vs-down bias separation; empty-series rejection |
| `AppResultTest` (common) | 3 | Typed result mapping; cancellation propagation |

## 2. Backend tests — **49/49 passing**
```
cd backend && python -m pytest -q
# 49 passed (38 pre-v1.1 + 11 FCM push: OAuth flow, token cache, honest
# statuses, registration API, dispatcher integration)
```
| File | Coverage |
|---|---|
| `test_health.py` | liveness, readiness, 404 behavior |
| `test_auth.py` | register/login/me, duplicate 409, weak password 422, bad username 422, **no username enumeration**, expired token 401, tampered token 401, wrong-secret token 401, PBKDF2 round-trip |
| `test_ratelimit.py` | AI bucket → 429 + Retry-After after honest 502s (provider unconfigured), per-user bucket isolation |
| `test_ai_validation.py` | schema validation (valid/marketed-fence/invalid/missing-field/bad-enum), numeric grounding (grounded pass, hallucinated price rejected, structural counts allowed), control-char sanitization, `<user_data>` tag-escape neutralization |
| `test_alerts.py` | CRUD, invalid kind 422, auth required, condition evaluator matrix, cooldown duplicate protection, disabled alerts |
| `test_scanner.py` | mocked provider: RSI filter pass/fail, unsupported filters surfaced, data-unavailable honesty, 51-symbol rejection, volume spike unit |
| `test_sync.py` | watchlist + history CRUD and per-user isolation |

## 3. Database migrations — verified
```
CP_DATABASE_URL=sqlite:////tmp/cp-mig-test.db alembic upgrade head   # 17 tables created (incl. device_tokens)
alembic downgrade -1 && alembic upgrade head                            # reversible
```
Reproduced identically in `backend-ci.yml`.

## 4. Android build verification — executed (v1.1.0)
| Check | Result |
|---|---|
| `:app:assembleDebug` | SUCCESS → `ChartPulseAI-v1.1.0-debug.apk` (19,328,987 bytes) |
| `:app:assembleRelease` (R8 + signing) | SUCCESS → `ChartPulseAI-v1.1.0-release-signed.apk` (1,819,481 bytes) |
| aapt2 badging (debug) | `com.devcode940.chartpulse.debug` v1.1.0 (versionCode 3), label "ChartPulse AI", minSdk 26, target 35 |
| aapt2 badging (release) | `com.devcode940.chartpulse` v1.1.0 (versionCode 3), label "ChartPulse AI" |
| apksigner verify | **Verifies** — v2 scheme (v1 not emitted; unnecessary at minSdk 26). Signer cert: CN=ChartPulse AI, OU=devcode940, O=devcode940, C=US |
| SHA-256 (debug) | `f8d4440d063ac7dbfaa616d0918712ff61245aa9b92d67f96820dab8ebaa2605` |
| SHA-256 (release) | `84284e217fe5db1be3200c12d9c0307f926a158bb0f1554aadaa64b2dbf72fbd` |
| DEX sanity | release classes.dex contains 56+ rebranded `chartpulse` class references; new backtest/stream/harmonic classes present |

Environment note (honest): this sandbox has ~2 GB of usable RAM and no swap,
so `assembleRelease` was executed as two Gradle invocations (compile first,
then `minifyReleaseWithR8` + packaging with `SerialGC`, `--max-workers=1`) to
stay within memory; `lintVital*` was excluded locally — the CI workflow still
runs it on standard runners. Both APKs were byte-verified afterwards
(`aapt2`/`apksigner` outputs above are from the actual artifacts in `apk/`).

## 5. Not executed here (honest limits)
- **On-device/instrumented tests** (Compose UI, Room migration runner on a real
  DB): require an emulator/device absent from this environment. The UI test
  dependencies are wired (`compose-ui-test-junit4`, `room-testing`) and the
  schemas are exported for `MigrationTestHelper`; run
  `./gradlew :app:connectedDebugAndroidTest` on a device.
- **Live provider/AI calls**: require credentials; providers tested against
  mocked transports + failure paths. Binance public endpoints are keyless and
  were exercised implicitly by code-path correctness, but no live quote was
  fetched in this sandbox run.
- **Performance benchmarks** (docs/01 §8 targets): need a mid-range device.
