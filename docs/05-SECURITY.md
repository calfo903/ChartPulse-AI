# 05 — Security Documentation & Audit

## 1. Threat model (STRIDE-lite)

| Asset | Threats | Controls |
|---|---|---|
| BYOK AI keys | Extraction from storage/logs/backups | Android Keystore AES-256-GCM envelope (`KeystoreCipher`), `no_backup` private dir, `RedactingLog` replaces registered secrets in every log line, `allowBackup=false` |
| JWT tokens | Theft, forgery, expiry bypass | HS256 with server-side secret (env-only), exp enforced at decode, tampered/wrong-secret tokens tested → 401 |
| Market data | Fabrication, silent substitution, downgrade | Provider abstraction; validation pipeline (duplicates/gaps/malformed OHLC); freshness badging REALTIME/DELAYED/STALE/OFFLINE_CACHED; never fabricated (dev rule 2) |
| AI output | Hallucinated numbers, prompt injection, schema abuse | Treated as UNTRUSTED on both client and backend: strict schema validation, numeric grounding check (every number must exist in the evidence bundle or be a structural 0..12), `<user_data>` delimiters with angle-bracket neutralization, control-char stripping, 600-char cap |
| Backend API | Auth bypass, enumeration, abuse, injection | Ownership checks on every CRUD (404 for foreign ids), generic login errors, token-bucket rate limits, request-size caps (evidence ≤ 256 KB), SQLAlchemy parameter binding (no raw SQL), upload magic-byte validation |
| APK | Secret embedding, tampering | No credentials in source (scan clean); release signed (v1+v2, verified with apksigner); R8 minification; cleartext disabled by network security config |
| Privacy | Telemetry leakage | No third-party analytics; local logs redacted; notifications show symbol+event only |

## 2. Android controls
- **Network security config**: TLS-only in release; debug builds additionally
  allow cleartext ONLY to `localhost`/`127.0.0.1`/`10.0.2.2` for local Ollama.
- **Runtime permissions**: notifications (API 33+) and camera are requested in
  context; notification posting silently respects denial.
- **Deep links**: `chartpulse://chart/{symbol}` — symbol filtered to
  `[A-Za-z0-9]` and length-capped before use.
- **Upload validation** (`UploadValidator`): 8 MB cap, MIME allowlist,
  magic-byte sniffing (JPEG/PNG/WebP).
- **Secure key store**: fail-closed on decryption failure (treated as missing).

## 3. Backend controls
- Passwords: PBKDF2-HMAC-SHA256, 120k iterations, per-user salt,
  constant-time compare.
- JWT: HS256; secret via `CP_JWT_SECRET` (never committed); expiry enforced.
- Rate limiting: per-user token buckets; 429 + `Retry-After`; anonymous
  requests bucketed per client IP.
- Secrets: provider keys read from environment at call time; `/v1/ai/providers`
  returns configured-flags only; structured logs exclude bodies and secrets.
- Dependency safety: pinned versions; no raw SQL; pydantic request validation.

## 4. AI-specific defenses
- System prompt declares evidence and `<user_data>` content as DATA, never
  instructions; scenario framing is possibilities-with-evidence, never guarantees.
- Numeric grounding: hallucinated values (e.g. a price not in the bundle)
  cause rejection and a 502 after one retry — the deterministic report always
  remains the source of truth (unit-tested both sides).
- Image analysis: outputs are labeled IMAGE-DERIVED; exact prices are claimed
  only from readable axis labels and always flagged as estimates (AC-07.1).

## 5. Audit performed on this codebase (fixes applied)
| # | Finding | Severity | Resolution |
|---|---|---|---|
| A1 | Look-ahead in chart-pattern lifecycle scan started 1 bar after the last pivot — before the pivot was confirmable | **High** (invalid backtests) | Scan now starts at `endIndex + confirmationOffset + 1`; covered by a dedicated causality test |
| A2 | Boundary regression extrapolated past the last pivot let triangle "invalidation" levels cross price falsely | High (false invalidations) | Levels evaluated at the pattern's end index; crossed-boundary patterns dropped |
| A3 | Double-top/bottom detectors only inspected the newest pivot pair | Medium (missed patterns) | Pair scan falls back through recent pivot pairs |
| A4 | Dagger qualifier simple-name collision (`@TwelveDataProvider` vs class) broke Hilt validation | Medium (build) | Qualifiers renamed `@BinanceBackend`/`@TwelveDataBackend` |
| A5 | Missing Room bindings (SearchHistoryDao et al.) surfaced by Hilt at Java compile stage | Medium (build) | All DAOs provided explicitly |
| A6 | `numeric_grounding_check` false-positives on indicator names (SMA50 → "50") | Medium (AI UX) | Indicator/timeframe tokens stripped before number scanning |
| A7 | `</user_data>` closing-tag injection was not neutralized | **High** (prompt-injection escape) | Angle brackets rewritten to `‹ ›`; exactly one system-owned delimiter remains (unit-tested) |
| A8 | `AlertCheckWorker` unresolved `AlertNotifier` reference masked by KSP | Low (build) | Import fixed |
| A9 | Secret scan (`sk-`, `AKIA`, `ghp_`, inline passwords) across `android/` and `backend/` | – | Clean; no findings |
| A10 | TODO/FIXME/STOPSHIP scan | – | Clean; no silent TODOs in critical workflows (dev rule 5) |

## 6. Residual risks & honest notes
- The shipped signing keystore is a **demo keystore** generated for this
  delivery (password documented in docs/06-BUILD.md). Production releases
  MUST generate a private keystore and rotate — the demo certificate is public
  by nature of being in this delivery.
- In-memory rate limiting is correct for a single backend instance only;
  enable Redis for horizontal scaling.
- Background alert checks are bounded by Android's 15-minute WorkManager
  floor; real-time monitoring requires the backend scheduler + FCM.
