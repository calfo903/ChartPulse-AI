# 01 — Product Requirements Document

Project: **ChartPulse AI** — premium native Android trading-analysis application
Version: 1.0.0 · Date: 2026-11-29 · Status: Baseline for v1.0.0 implementation

---

## 1. Product vision

ChartPulse AI is a professional market-analysis terminal for Android. It combines a real
interactive charting engine, genuine market data, deterministic technical computation,
mathematically validated pattern recognition, multi-timeframe intelligence, and an AI layer that
*explains* computed evidence — never invents it.

**Positioning statement:** the AI is an analytical assistant that narrates and reasons over
machine-computed evidence. It is explicitly *not* a guaranteed trading signal generator, and the
product says so wherever results are shown.

## 2. Personas

| Persona | Need |
|---|---|
| Active retail trader (P0) | Fast chart analysis on mobile, pattern context, risk levels before acting. |
| Swing trader (P0) | Multi-timeframe alignment, S/R zones, scenario planning with invalidation. |
| Analyst / learner (P1) | Understand *why* a setup is developing — transparent evidence, not black-box scores. |
| Multi-market observer (P1) | Scan crypto/forex/stocks/indices/commodities for setups across a watch universe. |

## 3. Scope

### In scope (v1.0.0)
- Markets: crypto (live, keyless public data), forex/stocks/indices/ETFs/commodities via BYOK
  providers that expose those classes (documented per provider).
- Chart engine: candlestick, OHLC, line, area, Heikin-Ashi; 9 timeframes; zoom/pan/crosshair;
  overlays (SMA, EMA, Bollinger, VWAP, Donchian, Ichimoku); panes for Volume, RSI, MACD, and
  more; drawing tools with persistence; chart templates.
- Deterministic analysis engine (pure Kotlin, unit-tested): indicators, swing points, market
  structure, S/R zones, 17 candlestick patterns, chart patterns with lifecycle and quality
  scoring, multi-timeframe alignment, scenario construction, backtesting.
- AI layer: provider-independent (OpenAI-compatible / Gemini / Anthropic / OpenRouter / Ollama),
  BYOK or backend proxy, strict output schema validation, anti-hallucination numeric check.
- Chart-image analyzer with clearly labeled image-derived limitations.
- Scanner, watchlists, alerts, analysis history, backtesting, settings/profile.

### Out of scope (v1.0.0)
- Order execution / brokerage integration (deliberately excluded; analysis only).
- iOS, web, desktop.
- Social/community features.
- Live streaming data for non-crypto classes (license-dependent; documented in 10).

## 4. Feature priorities and user stories

Priorities: **P0** = ship-blocking, **P1** = v1 required, **P2** = v1.x fast-follow acceptable.
Each story includes acceptance criteria (AC) that are testable.

### F-01 Home dashboard (P0)
- **US-01:** As a trader, when I open the app I see a market overview, favorites, movers, recent
  analyses, pattern alerts and a Quick Analyze action within 2 s of data availability.
- **AC-01.1:** Every displayed value originates from a live or cached provider response; the UI
  shows the data source and age badge (REAL-TIME / DELAYED / STALE / OFFLINE-CACHED).
- **AC-01.2:** With no provider reachable, the dashboard renders cached data with an OFFLINE
  banner — never fabricated values, never a blank crash.

### F-02 Markets module (P0)
- **US-02:** As a user I can search instruments by symbol or name, filter by market category
  (crypto/forex/stocks/indices/commodities/ETFs where supported), open details, and watchlist.
- **AC-02.1:** Search hits the configured provider's symbol directory; provider-specific symbol
  mappings are stored (e.g. `BTCUSDT` on Binance vs `BTC/USD` elsewhere) — symbols are never
  assumed universal.
- **AC-02.2:** Unknown symbol → explicit "not available at configured provider" state.
- **AC-02.3:** Price/change/volume/status render with source attribution.

### F-03 Chart engine (P0)
- **US-03:** As a trader I can open an interactive candlestick chart: pinch-zoom, pan, crosshair,
  OHLC readout, timeframe switching (1m→1M where the provider supports it), indicator overlays
  and sub-panes, drawing tools, and saved templates.
- **AC-03.1:** All chart math (HA candles, overlays, pane indicators) comes from `:core:analysis`
  and is unit-tested; the chart renders computed values, never approximations.
- **AC-03.2:** Drawings (H-line, trendline, channel, fib retracement/extension, rectangle, text)
  persist per instrument+timeframe in Room and restore exactly.
- **AC-03.3:** Chart layout/template (visible indicators, params, pane set) persists and restores.

### F-04 Pattern recognition engine (P0)
- **US-04:** As a user I get detected chart patterns and candlestick patterns with transparent
  evidence, lifecycle status, and quality score breakdown.
- **AC-04.1:** A pattern is only reported when its mathematical criteria are met; lifecycle
  states are exactly: CANDIDATE, FORMING, CONFIRMED, INVALIDATED, FAILED_BREAKOUT, COMPLETED.
- **AC-04.2:** Every result includes the evidence list (pivots, levels, measurements) used by the
  detector — no opaque scores.
- **AC-04.3:** Detector inputs strictly precede the detection bar (no look-ahead); covered by a
  dedicated unit test.

### F-05 AI analysis (P0)
- **US-05:** As a user I can generate a structured analysis report (bias, trend, structure,
  patterns, S/R, momentum, volume, volatility, MTF alignment, bull/bear/neutral scenarios,
  confirmation & invalidation conditions, optional entry/stop/target/R:R, conflicting evidence,
  limitations) from computed evidence.
- **AC-05.1:** The LLM receives only computed evidence JSON + rendering instructions; indicator
  values and prices in the narrative are validated against the evidence bundle — any number not
  present in the evidence causes rejection and retry once, then an explicit failure state.
- **AC-05.2:** Report preserves: timestamp, instrument, timeframe(s), data source, data
  freshness, config, provider/model, evidence, pattern states, report version.
- **AC-05.3:** No AI provider configured → the deterministic report still renders; the AI
  narrative section shows "not configured" guidance.

### F-06 Multi-timeframe analysis (P0)
- **AC-06.1:** Configurable combinations (1m+5m+15m … 4h+1D+1W); report alignment score with
  explicit weighting (higher timeframe dominates), conflicts surfaced, never hidden.
- **AC-06.2:** A lower-timeframe signal can never override higher-timeframe structure in the
  combined bias — enforced in code and unit-tested.

### F-07 Chart-image analyzer (P1)
- **AC-07.1:** Image-derived observations are labeled "IMAGE-DERIVED — visual estimate"; exact
  prices are never claimed unless readable from axis labels with confidence, and even then
  flagged as estimates.
- **AC-07.2:** Upload size/type validated; crop + compress; progress; cancellation.

### F-08 Market scanner (P1)
- **AC-08.1:** Filters: pattern type/status/direction, breakout/breakdown, RSI/MACD conditions,
  EMA cross, volume spike, S/R proximity, trend strength, volatility, MTF alignment.
- **AC-08.2:** Results carry symbol, market, price, change, timeframe, pattern + status, evidence
  summary, score breakdown, data freshness; sortable, savable, open-on-chart.
- **AC-08.3:** Scanning respects provider rate limits (sequential batches, adaptive backoff) and
  server limits when run via backend.

### F-09 Watchlists (P0)
- Multiple lists, reorder, favorites, notes, mini charts, pattern status, offline access,
  import/export (JSON), optional cloud sync when authenticated (backend).

### F-10 Alerts (P0)
- Price level/cross, pattern detection/confirmation/invalidation, breakout/breakdown, RSI/MACD,
  MA cross, volume spike, MTF alignment.
- **AC-10.1:** Local evaluation on app usage + WorkManager periodic checks; push via backend/FCM
  when configured. The app never claims uninterrupted real-time monitoring on Android background
  execution alone — the Alerts screen states the actual polling behavior.
- **AC-10.2:** Duplicate-alert suppression within a cooldown window; history with timestamps in
  the user's timezone.

### F-11 Backtesting (P1)
- **AC-11.1:** Replay uses only data at or before the signal bar; execution at next bar open with
  fees/spread/slippage; MFE/MAE, win rate, profit factor, expectancy, max drawdown; breakdowns by
  pattern/timeframe/instrument/regime; false-positive analysis.
- **AC-11.2:** Every report carries the disclaimer that historical results do not guarantee
  future performance.

### F-12 Analysis history (P1)
- Save, search, filter, favorite, compare, reopen chart, export (JSON/markdown), delete;
  optional cloud sync.

### F-13 Profile & settings (P0)
- Theme (dark/light/system), data provider config, AI provider config (BYOK, encrypted at
  rest), notification prefs, usage/cost tracking, data-source status, disclaimers, local auth
  (device-bound) with optional backend account.

## 5. Data-provider requirements
- Abstraction: `MarketDataProvider` interface; per-provider symbol mapping tables; capability
  flags (categories, timeframes, real-time vs delayed, streaming).
- Ship with a keyless provider that works out of the box for crypto (Binance public REST) and
  adapter scaffolds for key-required providers (e.g. Twelve Data, Alpha Vantage, Polygon) —
  clearly documented in `docs/10-EXTERNAL-SERVICES.md`.
- Data integrity pipeline: timestamp monotonicity, duplicate detection, gap detection, price
  sanity (positive, OHLC relationships), timezone normalization to UTC epoch, quality flags on
  every series. Fabricating data is prohibited.

## 6. AI requirements
- Provider-independent interface; structured JSON output; strict schema validation; numeric
  grounding check; vision-capable routing for image analysis; timeouts, cancellation, retry with
  backoff; rate-limit handling; usage and cost tracking; no keys in the APK or logs; backend
  proxy mode for shared credentials.

## 7. Security requirements (summary — full model in 05-SECURITY)
- Zero hardcoded credentials; secrets in Android Keystore-backed storage; TLS enforced via
  network security config (cleartext only to loopback/emulator in debug builds for Ollama);
  redacted logging; input validation; upload limits; AI output treated as untrusted data;
  backend: authn/authz, rate limiting, injection and prompt-injection defenses, output schema
  validation, secrets server-side only.

## 8. Non-functional requirements
- Cold start < 2.5 s on mid-range device; chart interaction ≥ 55 fps for 1,500 visible candles;
  engine computes 1,500-bar full analysis < 300 ms on JVM (measured in tests where feasible);
  APK size < 35 MB; offline-first for watchlists/history/drawings; crash-free sessions ≥ 99.5%;
  all deterministic logic covered by unit tests (targets: indicators, patterns, MTF, backtest,
  validation — see docs/07-TESTING.md for the actual executed results).
