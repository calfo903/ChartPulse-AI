# 10 — External Services, Credentials & Licensing

The app works out of the box for **crypto market data** with no keys at all.
Everything else is gated behind clearly documented credentials.

## Market data
| Provider | Coverage | Key needed | Notes |
|---|---|---|---|
| **Binance public REST** (default, keyless) | Crypto spot (OHLCV, 24h tickers, symbol directory) | No | Weight-based local budget (≤3000/min of 6000); 429/418 honored with Retry-After; delayed=false (real-time) |
| **Twelve Data** | Forex, stocks, indices, ETFs, commodities, crypto | Yes (BYOK, Profile screen) | Endpoint/plan dependent: real-time vs delayed, outputsize caps, symbol-search quotas. The adapter surfaces plan limitations rather than hiding them |
| Alpha Vantage / Polygon / others | — | — | Not bundled; add a `MarketDataProvider` implementation — the abstraction (docs/02 §7) needs no core changes |

## AI providers (BYOK — keys live on-device, Keystore-encrypted)
| Provider | Vision | Endpoint |
|---|---|---|
| OpenAI | yes | `https://api.openai.com/v1` (configurable) |
| OpenRouter / vLLM / LM Studio | varies | any OpenAI-compatible base URL |
| Ollama (local) | model-dependent | `http://10.0.2.2:11434/v1` from the emulator — **debug builds only** (network security config) |
| Gemini | yes | generativelanguage.googleapis.com |
| Anthropic | yes | api.anthropic.com/v1/messages |

**Backend proxy mode:** set `CP_OPENAI_API_KEY` / `CP_ANTHROPIC_API_KEY` /
`CP_GEMINI_API_KEY` on the server; clients point at the backend URL and never
hold keys. Usage is metered per user in `api_usage`.

## Firebase (optional)
Cloud auth + FCM push require a Firebase project: place
`google-services.json` and enable the plugin — deliberately NOT wired by
default so the project builds and runs without your Firebase credentials.
Without it: local-first accounts are skipped, alerts run locally, and server
alerts degrade to in-app polling.

## Firebase Cloud Messaging (v1.1)
Server-side only. Provide a Firebase **service account** (project ≥ Editor on
FCM) via `CP_FCM_SERVICE_ACCOUNT_JSON` (inline JSON) or
`CP_FCM_SERVICE_ACCOUNT_FILE`. The backend exchanges a signed JWT (RS256) for
OAuth tokens and calls FCM HTTP v1. Without it the app still works: alerts
fire locally on-device; server-side push status stays honestly
`fcm_disabled`. The Android client itself needs no google-services.json —
push arrives as standard notifications sent by your backend.

## News
Requires a licensed provider (e.g. Briefing/ Benzinga/NewsAPI with commercial
terms). Not integrated in v1.0.0 by design — no fake feeds.

## Licensing notes
- Binance public API usage is subject to Binance's terms and rate limits; the
  app respects weight budgets and backoff.
- Twelve Data requires acceptance of its terms; redistribution of its data
  inside your own product may need a commercial plan.
- Market data displayed is attributed per provider in the UI (source badges).
- This product is an analysis tool; it is not a trading or investment advisory
  service. No warranty of fitness for trading decisions.
