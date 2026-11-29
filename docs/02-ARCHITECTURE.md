# 02 — Architecture

## 1. System overview

```
┌───────────────────────────────  Android app (Kotlin, Compose, M3)  ───────────────────────────────┐
│                                                                                                   │
│  ui (Compose screens + ViewModels, MVVM/UDF)                                                      │
│    home · markets · chart · analyze · image · scanner · watchlist · alerts · history · profile     │
│            │                │            │                                                        │
│            ▼                ▼            ▼                                                        │
│  repositories (:core:data) ──► deterministic analysis engine (:core:analysis, pure Kotlin)        │
│            │                │            │                                                        │
│   Room / DataStore    :core:network   :core:network AI clients (BYOK from :core:security)          │
│            │                │            │                                                        │
└────────────┼────────────────┼────────────┼────────────────────────────────────────────────────────┘
             │                ▼            ▼ (optional: route AI through backend proxy)
             │      Market data APIs      AI provider APIs
             ▼                 (Binance public, TwelveData,   (OpenAI, Gemini, Anthropic,
        (optional) cloud       AlphaVantage, Polygon...)        OpenRouter, Ollama-local)
   Backend (FastAPI + PostgreSQL): auth, AI proxy w/ server-side keys, scanner jobs,
   scheduled alerts + FCM push, analysis sync, usage metering, rate limiting
```

## 2. Android module graph (pragmatic modularization)

| Module | Type | Responsibility |
|---|---|---|
| `:app` | android lib→application | Navigation, screens, ViewModels, Hilt aggregation, WorkManager workers, notifications |
| `:core:common` | **pure Kotlin JVM** | `AppResult`/`AppError` taxonomy, injectable clock |
| `:core:analysis` | **pure Kotlin JVM** | The deterministic brain: OHLCV model + validation, indicators, swings, structure, S/R, candlestick patterns, chart patterns, MTF, scoring, scenarios, backtesting. Zero Android dependencies — fully unit-testable on any JVM |
| `:core:designsystem` | android lib | Material 3 dark/light trading-terminal theme, typography (tabular figures), shared components (PriceText, StateView, badges) |
| `:core:data` | android lib | Room database (watchlists, alerts, analyses, drawings, chart configs, search history, symbol mappings), DataStore preferences, repository implementations, caching + staleness policy |
| `:core:network` | android lib | OkHttp/Retrofit stack, market-data providers (Binance public + BYOK adapters), AI provider clients, DTO↔domain mappers, connection state |
| `:core:security` | android lib | Keystore-backed AES-GCM encryption for BYOK keys, redacting logger, input/upload validators |

Dependency direction: `app → data → network/analysis/security → common`. The engine
(`:core:analysis`) depends only on `:core:common` — it never touches Android or network code,
which guarantees the math cannot be contaminated by UI or provider concerns.

**Why this module split (and not more):** features remain packages inside `:app` because no
feature is shared or independently releasable; splitting them would add build complexity with no
architectural benefit at this product size (development rule 15).

## 3. Layering & data flow (MVVM + UDF)

```
UI event ──► ViewModel.onEvent() ──► use case / repository call (suspend)
                                        │
                              AppResult<T> (typed errors, no thrown exceptions across layers)
                                        │
ViewModel reduces events+results into a single immutable UiState (StateFlow)
                                        │
                                Compose renders state
```

- ViewModels expose `StateFlow<UiState>` and accept events; one-way data flow, no callbacks.
- Repositories return `AppResult`; network/database exceptions are mapped to `AppError` at the
  boundary and never silently swallowed (development rule 13).
- Caching policy per repository: fresh TTL per timeframe (e.g. 1m→15 s … 1D→15 min), stale-but-
  usable window, then OFFLINE-CACHED banner data. `DataFreshness` (REALTIME/DELAYED/STALE/CACHED)
  travels with every quote/candle batch so the UI can badge it.

## 4. Chart engine decision

**Custom Canvas engine in Compose** (not a third-party SDK):
- Total control of candle rendering, crosshair, drawing tools, and pattern annotations — none of
  the maintained native SDKs cover drawing-tool persistence + pattern overlays + Material theming.
- Rendering is stateless-per-frame: `ChartViewport` (visible candle range, price range) + list of
  `ChartSeries`/`ChartAnnotation` → drawn in one `Canvas` pass; pinch/pan mutate the viewport via
  `detectTransformGestures`; long-press drives the crosshair; selected-candle OHLC renders in a
  readout bar.
- Performance: only visible candles (≤ ~400 on screen) are drawn per frame; indicators are
  precomputed by the engine once per data/param change (memoized in the ViewModel), not per frame.
- Sub-panes (volume/RSI/MACD/ADX/Stoch/CCI/OBV) are additional Canvas rows sharing the time axis
  and crosshair state.
- Heikin-Ashi transform is computed in `:core:analysis` (tested), not in UI code.

## 5. Analysis pipeline (deterministic core, AI as narrator)

```
OHLCV ─► DataValidator ─► indicators ─► swings ─► structure ─► S/R zones
                     └► candlestick patterns   └► chart patterns (lifecycle + scores)
                                  │
                     MultiTimeframeAnalyzer (HTF-dominant alignment)
                                  │
                     TechnicalAnalyzer.analyze() ─► AnalysisReport (evidence-rich, machine-readable)
                                  │
              optional: AiNarrator → provider → strict schema + numeric grounding check
                                  → narrative attached to the same report (never replaces it)
```

The LLM receives the evidence bundle as JSON plus a rendering contract. It cannot introduce
prices/indicator values: every number in the narrative must match a number in the evidence bundle
(enforced by `AiOutputValidator` in the backend and mirrored client-side).

## 6. AI provider design

- `AiProvider` interface: `completeStructured(request): AppResult<AiStructuredResponse>` with
  `visionCapable` capability flag.
- Implementations: `OpenAiCompatibleClient` (covers OpenAI, OpenRouter, Ollama, vLLM — base-URL
  driven), `GeminiClient`, `AnthropicClient`.
- Client concerns: timeout, cancellation via coroutine scope, retry with exponential backoff +
  jitter on 429/5xx (respecting `Retry-After`), rate-limit handling, usage/cost accounting where
  the provider reports tokens.
- Key custody: BYOK stored via `:core:security` (Keystore AES-GCM envelope, key material never in
  logs or backups) **or** proxied through the backend (`/v1/ai/*` with server-side keys). The APK
  ships with zero embedded credentials.

## 7. Market-data design

- `MarketDataProvider` interface: symbol search, metadata, historical OHLCV, quotes, market
  status, capabilities (categories/timeframes/delay/streaming).
- `BinancePublicProvider`: keyless REST (klines, ticker24h, exchangeInfo) — crypto works out of
  the box. Rate limits enforced locally (weight-based) with backoff.
- `TwelveDataProvider`, `AlphaVantageProvider`: functional adapters requiring user/API keys
  (forex/stocks/indices/ETF/commodity coverage depends on the plan — honestly surfaced in UI).
- `SymbolDirectory` maintains per-provider symbol mappings (Room table) — symbols are never
  assumed portable across providers.
- Integrity pipeline (`:core:analysis` `SeriesValidator`): monotonic timestamps, duplicate
  candles, gap detection, OHLC sanity (h≥max(o,c), l≤min(o,c), positive prices), timezone
  normalization to epoch-millis UTC; quality report attached to every batch.

## 8. Alerts design

- Local: alert definitions in Room; evaluation via (a) in-app quote flow when the app is open,
  (b) WorkManager periodic worker (Android floor: 15 min) — the UI states this honestly.
- Server (optional, when backend configured): scanner/alert scheduler evaluates rules and pushes
  via FCM; the app registers tokens and routes. Both paths share the same condition evaluator
  contract to avoid divergence.

## 9. Backend (FastAPI + PostgreSQL)

Endpoints (full contract in `04-API.md`): health, auth (register/login/me, JWT), AI proxy with
server-side provider keys + strict output validation + numeric grounding + prompt-injection
sanitization, scanner runs, alerts CRUD + scheduler + push, watchlist/history sync, usage.
Tech: SQLAlchemy 2, Alembic migrations, token-bucket rate limiting (Redis optional, in-memory
fallback), structured JSON logging, no secrets in logs.

## 10. Threading & performance

- All I/O on `Dispatchers.IO`; engine computations are pure CPU functions (main-safe by design,
  but scheduled on `Dispatchers.Default` for large series); UI state emitted on Main.
- Chart: memoized indicator caches keyed by (symbol, timeframe, params, last-candle-open-time);
  viewport-only drawing; no allocations in the draw pass beyond reusable paths.
- Series cap: provider fetch windows sized per timeframe; Room stores at most `maxHistoryBars`
  per (symbol, timeframe) with trim-on-insert.
