# 03 — Database Design

Two persistent stores exist by design: **Room** on the device (offline-first,
source of truth for user data) and **PostgreSQL** on the backend (cloud sync,
AI proxy accounting, scheduled alerts). They never write each other's tables;
sync flows through explicit versioned JSON payloads.

## 1. Android Room schema (v2 — exported to `android/core/data/schemas/`)

| Table | Purpose | Notes |
|---|---|---|
| `watchlists` | Multiple named lists | ordered by `position` |
| `watchlist_items` | Symbols per list | UNIQUE(watchlistId, symbol); favorites, notes, per-provider id |
| `alerts` | Alert definitions | kind + params JSON, cooldown, last triggered |
| `alert_events` | Alert history | indexed (alertId, triggeredMillis) |
| `analysis_history` | Saved reports | full provenance: provider, freshness, version, AI model, evidence JSON |
| `chart_drawings` | Drawing objects | per (symbol, timeframe); points JSON |
| `chart_templates` | Saved chart layouts | overlays + panes JSON, optional per-symbol |
| `search_history` | Symbol search history | trimmed after 30 days |
| `symbol_mappings` | Provider symbol mapping | UNIQUE(providerId, canonicalSymbol) — symbols never assumed portable |
| `scanner_configs` | Saved scans | filters + symbols JSON |
| `image_analyses` | Image-analysis records | added in migration 1→2 |

Migrations are explicit (`ChartPulseDatabase.MIGRATION_1_2`) and the schema JSON is
exported via the KSP `room.schemaLocation` argument so `MigrationTestHelper`
can verify every upgrade (see docs/07-TESTING.md).

## 2. Backend PostgreSQL schema (`backend/app/db/models.py`, Alembic)

| Table | Purpose |
|---|---|
| `users` | accounts (PBKDF2 password hashes) |
| `user_preferences` | per-user settings mirror |
| `api_usage` | AI proxy accounting: route, provider, model, tokens, cost |
| `ai_providers` | provider metadata (health, capability) — **no secrets stored** |
| `instruments` | canonical instrument directory |
| `symbol_mappings` | provider-specific symbol resolution |
| `watchlists`, `watchlist_items` | cloud mirror of device watchlists |
| `alerts`, `alert_events` | server-side scheduled alerts + push state |
| `analysis_reports` | cloud analysis history (report + evidence JSON) |
| `scanner_configs`, `scanner_results` | scanner definitions and run outputs |
| `backtest_runs` | backtest configs/results (disclaimer stored with each run) |
| `chart_drawings` | optional drawing sync |

Indices: `api_usage(user_id, created_at)`, `analysis_reports(user_id, symbol,
analysis_timestamp)`, `alert_events(alert_id, triggered_at)`, plus the two
composite indices added in migration `0002_scan_alert_indices`.

## 3. Conventions

- All timestamps are UTC epoch millis (device) / `timestamptz` (server).
- Device tables use `AUTOINCREMENT` long PKs; sync payloads carry a client
  UUID + `updatedAtMillis` for last-write-wins merge.
- JSON columns are versioned: every stored report embeds `reportVersion`.
- Migration discipline: schema changes ship as new Alembic revisions
  (`0002_scan_alert_indices` demonstrates the pattern); the baseline is
  generated from the SQLAlchemy metadata so models cannot drift from 0001.
