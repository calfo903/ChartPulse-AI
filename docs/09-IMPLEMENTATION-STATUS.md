# 09 — Implementation Status (honest matrix)

Applies to **v1.0.1 "ChartPulse AI"** (rebrand of v1.0.0 "AI Chart Analyzer";
every row below was re-verified after the rename — see docs/07).

Legend: **VERIFIED** = built/executed in this environment with results in
docs/07 · **SHIPPED** = real code shipped, compiles (APK built), runtime needs
hardware/credentials · **SCAFFOLD** = working adapter skeleton that requires a
credential/license to become live · **NOT INCLUDED** = deliberately out of scope.

## Android application
| Area | Status | Notes |
|---|---|---|
| Navigation (5 sections + deep links) | SHIPPED | Home/Markets/Analyze/Watchlist/Profile; chart/scanner/alerts/history/image routes; symbol sanitized |
| Home dashboard | SHIPPED | Favorites, movers, recent analyses, offline banner, quick actions; all values provider-backed |
| Markets module | SHIPPED | Debounced search with history, category filters, provider symbol mapping display, honest empty/error states |
| Chart engine | SHIPPED | Candle/OHLC/Line/Area/Heikin-Ashi; pinch/pan/crosshair + OHLC readout; 9 timeframes; SMA/EMA/BB/VWAP/Donchian/Ichimoku overlays; Volume/RSI/MACD panes; drawing tools (H-line, trendline, channel, fib retrace, fib extension, rectangle) persisted per symbol+tf |
| Ichimoku overlay rendering | SHIPPED | Full system (Tenkan/Kijun/SpanA/SpanB/Chikou, displacement-correct) as a chart overlay toggle (v1.1) |
| Fibonacci extension drawing | SHIPPED | 0/1/1.272/1.618/2/2.618 level set, persisted with other drawings (v1.1); channel tool also exposed |
| Pattern engine | VERIFIED | 17 candlestick + reversal/continuation/advanced chart patterns + harmonics (Gartley/Bat/Butterfly/Crab), lifecycle (CANDIDATE→FORMING→CONFIRMED→INVALIDATED→FAILED_BREAKOUT→COMPLETED), transparent scores; engine tests 84/84 green |
| Deterministic analyzer | VERIFIED | Full AnalysisReport incl. scenarios, confirmation/invalidation conditions, conflicts, limitations |
| Multi-timeframe | VERIFIED | HTF-dominant weighting, conflict surfacing; unit-tested |
| AI analysis | SHIPPED | Evidence bundle → provider → schema+grounding validation; BYOK or backend proxy; failure is explicit |
| AI chart-image analyzer | SHIPPED | Photo picker, validation (magic bytes, 8 MB), compression, IMAGE-DERIVED labeling, limitations; needs a vision-capable BYOK key |
| Scanner | SHIPPED | Full engine per symbol, sequential + paced, filter set, open-on-chart |
| Watchlists | SHIPPED | Multiple lists, favorites, notes, quotes, JSON export/import |
| Alerts | SHIPPED | 5 local condition types, cooldown duplicate protection, WorkManager ≥15 min (honestly disclosed), event history; FCM path requires backend |
| Backtesting UI | SHIPPED | Backtest screen (v1.1): 4 causal signal sources (EMA cross, RSI reversion, candlesticks, chart patterns incl. harmonics), equity curve, full metrics, trades list, disclaimer. Engine VERIFIED (fees/spread/slippage/MFE/MAE/PF/drawdown/walk-forward) |
| Live kline streaming | SHIPPED | Binance public WS (v1.1): reconnect + exponential backoff, parser unit-tested, LIVE badge; honest fallback to REST freshness on disconnect |
| History | SHIPPED | Search, favorites, delete, provenance per report |
| Profile/Settings | SHIPPED | Theme, BYOK management (redacted status), provider/model/base-URL, backend proxy toggle, disclaimers |

## Engine (:core:analysis, pure Kotlin)
| Component | Status |
|---|---|
| OHLCV model + validation + Heikin-Ashi | VERIFIED (unit tests) |
| Indicators: SMA, EMA, Bollinger, VWAP, Donchian, Ichimoku, RSI, MACD, ATR, ADX/±DI, Stochastic, CCI, OBV, volume trend/spike | VERIFIED vs independent Python reference (1e-6) |
| Swings, structure (HH/HL/LH/LL, BOS/CHoCH), S/R zones | VERIFIED |
| Chart patterns + lifecycle + scoring | VERIFIED |
| MTF analyzer | VERIFIED |
| TechnicalAnalyzer orchestrator | VERIFIED |
| Backtester + walk-forward | VERIFIED |

## Backend
| Area | Status |
|---|---|
| Auth (PBKDF2 + JWT) | VERIFIED (38/38 tests incl. expiry/tamper/enumeration cases) |
| AI proxy with trust boundary | VERIFIED (schema, grounding, injection-escape tests; provider calls mocked — live keys not present) |
| Alerts + cooldown + events | VERIFIED |
| Sync (watchlists/history) | VERIFIED |
| Scanner (reduced evaluator) | VERIFIED with mocked market data |
| Rate limiting | VERIFIED (token buckets; Redis path is config-ready, not exercised) |
| Alembic migrations | VERIFIED (up→down→up) |
| FCM push | SHIPPED (v1.1): device-token registration API, HTTP v1 dispatch with RS256 OAuth (token cached), honest per-device statuses (sent/fcm_disabled/no_devices/error_*); needs the operator's Firebase service account to send for real |
| Redis-backed limiter | SCAFFOLD (interface + graceful fallback) |

## Deliberately NOT included (v1.0.0 scope)
- Order execution / brokerage integration.
- Live streaming was excluded from v1.0.0 and **shipped in v1.1** (Binance
  public WS with reconnect/backoff; see SHIPPED rows above).
- Harmonic pattern family beyond AB=CD measured move: **implemented in v1.1**
  (Gartley, Bat, Butterfly, Crab with canonical ratio windows + tests). Still
  excluded: exotic extensions (Shark, Wolfe, 5-0) until their ratio sets get
  the same validated treatment.
- News integration (requires a licensed provider).
