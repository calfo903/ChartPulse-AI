# 11 — Google Play Store listing & release guide (v1.1.0)

Everything below reflects what the app actually does (docs/09). Nothing in
the listing overpromises: ChartPulse AI is an analysis/education tool — it
does not execute trades, hold funds, or promise profits.

## 1. Store listing (copy-paste ready)

**App name** (30 chars max)
```
ChartPulse AI: Charts & Signals
```
Note: if "Signals" reads as trading advice to review, use `ChartPulse AI — Chart Analysis`.

**Short description** (80 chars max)
```
Pro charts, pattern detection, AI-annotated technical analysis, backtests.
```

**Full description**
```
ChartPulse AI is a professional charting and market-research workstation for
your phone — built for traders who want real tools, not hype.

CHARTS
• Candlestick, OHLC, line, area and Heikin-Ashi charts on 9 timeframes
  (1m → 1M), with pinch-zoom, pan, crosshair and per-bar OHLCV readout.
• Overlays: SMA, EMA, Bollinger Bands, VWAP, Donchian, full Ichimoku system.
• Sub-panes: Volume, RSI, MACD. Every indicator is computed by an auditable,
  unit-tested engine — validated against an independent reference implementation.
• Drawing tools: horizontal lines, trendlines, channels, Fibonacci retracements
  and extensions, rectangles — saved per symbol & timeframe.
• Live prices via public exchange streams (LIVE badge; falls back to clearly
  labeled delayed/cached data when offline).

PATTERN DETECTION (deterministic, no guessing)
• Chart patterns: head & shoulders, double/triple tops & bottoms, triangles,
  wedges, flags, channels, cup & handle, measured moves — plus harmonic
  Gartley, Bat, Butterfly and Crab with full XABCD ratio evidence.
• 17 candlestick patterns with transparent strength scoring.
• Every detection carries its lifecycle: forming → confirmed → invalidated —
  with the exact evidence that produced the verdict.

AI ANALYSIS (assistant, not oracle)
• The AI explains COMPUTED evidence (indicators, structure, patterns); it
  cannot invent numbers — outputs are schema-validated and numerically
  grounded before display.
• Chart-image analyzer: upload a screenshot and get visual observations,
  always labeled IMAGE-DERIVED.
• Bring your own key (OpenAI-compatible, Gemini, Anthropic) — stored in the
  Android Keystore, never sent anywhere except the provider you choose.

RESEARCH TOOLS
• Multi-timeframe alignment (HTF-dominant), market scanner, multiple
  watchlists with sparklines, price/pattern/indicator alerts, analysis
  history with full provenance.
• Backtesting with strict no-look-ahead discipline: next-bar fills, fees,
  spread, slippage, MFE/MAE, profit factor, drawdown, walk-forward.

HONESTY FIRST
• Market data is never fabricated. If a source is delayed, the app says so.
• Analysis is informational only — not financial advice. Historical
  evaluation is not a prediction. No signal is ever "guaranteed".
```

**Graphics checklist** (assets must be produced at release time):
- App icon 512×512 PNG (reuse the adaptive-icon vector foreground).
- Feature graphic 1024×500 (dark terminal motif, chart + pulse line).
- Phone screenshots 1080×1920+ : Home · Markets · Chart (with overlays +
  drawing) · Pattern evidence sheet · Analyzer report · Backtest metrics ·
  Image analyzer. Capture on a device/emulator — never fabricate UI.

## 2. Data safety form (Play Console answers)

| Question | Answer | Basis |
|---|---|---|
| Does your app collect or share user data? | No data shared with third parties | No analytics/ads SDKs; network calls go only to the providers the user configures |
| Data collected (ephemeral/server-side)? | None required; app works without an account | Local-first; the optional self-hosted backend is the operator's own infrastructure |
| Is data encrypted in transit? | Yes | TLS only; cleartext localhost is allowed solely for local dev servers |
| Can users request data deletion? | Yes — uninstall removes all local data; self-hosted backend exposes DELETE endpoints | Room + DataStore live in app-private storage |
| Credentials stored? | User API keys encrypted at rest with Android Keystore (AES-256-GCM) | `core:security` |
| Location/ad tracking? | No | No permissions beyond INTERNET, POST_NOTIFICATIONS, CAMERA (optional capture) |

**Privacy policy URL**: required by Play. Host the summary in docs/05 §"Privacy"
on the project site (content: no data collection, BYOK storage, disclaimers).

## 3. Content rating questionnaire
- No user-generated content sharing, no gambling/real-money features,
  no purchases inside the app, no ads → **Everyone / 3+**.
- Financial-features declaration: "Informational only — no trading, no
  payments, no storage of financial accounts." (Play's finance policy
  category: not applicable / informational app.)

## 4. Release checklist (do in order)
1. Rotate the signing key: generate YOUR private keystore (docs/06 §4) — the
   delivered demo keystore must never ship to production.
2. `gradle :app:assembleRelease` with your env-based signing vars; verify with
   `apksigner verify --print-certs`; record SHA-256.
3. Run the full suite: engine tests + backend tests (docs/07).
4. Internal testing track first: install, exercise chart/streaming/BYOK AI on
   a real device; confirm the POST_NOTIFICATIONS prompt and camera-optional flow.
5. Complete Data safety + Content rating + Ads declarations in Play Console.
6. Staged rollout 10% → 50% → 100%.

## 5. Known disclosure obligations
- Alerts: Android limits background checks to ≥15-minute periodic work — the
  UI states this on the alerts screen.
- Delayed data: providers without real-time licensing are labeled DELAYED.
- AI outputs: always labeled as explanations of computed evidence, with
  explicit limitation notes. Image analyses are labeled IMAGE-DERIVED.
- Not financial advice: shown on analysis, backtest and image screens.
