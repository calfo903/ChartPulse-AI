# 04 — Backend API Contract

Base URL: `https://<host>` · Auth: `Authorization: Bearer <JWT>` unless noted.
Errors: structured `{"detail": "..."}`; 401 invalid/expired token, 429 rate
limited (with `Retry-After`), 502 rejected AI output.

## Health
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | – | Liveness. |
| GET | `/ready` | – | DB round-trip check. |

## Auth
| Method | Path | Auth | Body | Notes |
|---|---|---|---|---|
| POST | `/auth/register` | – | `{username, password}` | PBKDF2-hashed; 201 → token. 409 duplicate, 422 weak password. |
| POST | `/auth/login` | – | `{username, password}` | Generic 401 for unknown-user AND wrong-password (no enumeration). |
| GET | `/auth/me` | ✓ | – | `{id, username}`. |

## AI proxy (server holds provider keys; client never sees them)
| Method | Path | Auth | Body | Notes |
|---|---|---|---|---|
| POST | `/v1/ai/narrative` | ✓ | `{evidence_bundle, user_note?, include_entry_levels}` | 3 gates: size cap + prompt-injection sanitization → provider call (timeout/retry) → **strict schema + numeric grounding** (ungrounded numbers → 502, never returned). Rate limit: 10/min/user. |
| GET | `/v1/ai/providers` | ✓ | – | Configured providers (booleans only — no key material). |

## Alerts
| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/v1/alerts` | ✓ | `{symbol, kind, params, cooldown_minutes}`; kinds: price_above, price_below, cross_above, cross_below, rsi_above, rsi_below, volume_spike. |
| GET | `/v1/alerts` | ✓ | List own alerts. |
| DELETE | `/v1/alerts/{id}` | ✓ | Ownership enforced (404 for foreign ids). |
| GET | `/v1/alerts/{id}/events` | ✓ | Last 100 events with push status. |

`maybe_trigger` implements **duplicate protection**: no re-trigger inside the
cooldown window; disabled alerts never fire.

## Sync
| Method | Path | Auth | Notes |
|---|---|---|---|
| POST/GET | `/v1/watchlists` | ✓ | Create/list watchlists (uppercase normalization). |
| DELETE | `/v1/watchlists/{id}` | ✓ | Ownership enforced. |
| POST/GET | `/v1/history` | ✓ | Save/list analysis reports (`?symbol=` filter). |
| DELETE | `/v1/history/{id}` | ✓ | Ownership enforced. |

## Scanner
| Method | Path | Auth | Body | Notes |
|---|---|---|---|---|
| POST | `/v1/scanner/run` | ✓ | `{symbols[], timeframe, filters}` | Max 50 symbols/request; paced ≤ 4 runs/min/user. Reduced deterministic evaluator (RSI/EMA-cross/volume-spike/price-levels); unsupported filters are REPORTED per result, never silently ignored; data failures are reported as `data unavailable`. |

## Push (FCM, v1.1)
| Method | Path | Auth | Body | Notes |
|---|---|---|---|---|
| POST | `/v1/push/register` | ✓ | `{token, platform: android\|ios\|web}` | Binds a device token to the calling user; idempotent. |
| POST | `/v1/push/unregister` | ✓ | `{token}` | 404 when not registered. |
| GET | `/v1/push/devices` | ✓ | — | This user's registered devices. |

Alert events carry honest `push_status`: `sent` / `fcm_disabled` /
`no_devices` / `error_*`. Delivery requires the operator's Firebase service
account (docs/10); nothing is ever reported "sent" that was not sent.

## Rate limiting
Token buckets per (bucket, user-or-IP): default 120/min, auth 20/min,
AI 10/min, scanner 4/min (configurable via `CP_RATE_LIMIT_*`). In-memory
default; `CP_REDIS_URL` switches to a shared backend (graceful in-memory
fallback if Redis is unreachable).

## AI trust boundary (mirrors the client, docs/05-SECURITY §5)
1. `sanitize_user_text` + `<user_data>` delimiters (angle brackets rewritten).
2. Provider call with timeout; 429/5xx retried with backoff honoring `Retry-After`.
3. `validate_narrative_schema` (strict JSON: bias enum, non-trivial scenario strings, list types).
4. `numeric_grounding_check`: every number in the narrative must exist in the
   evidence bundle (±0.011 tolerance) or be a structural count 0..12. Indicator
   names with digits (SMA50, RSI14, H1) are token-stripped before scanning.
