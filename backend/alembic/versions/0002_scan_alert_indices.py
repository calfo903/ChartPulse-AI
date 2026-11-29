"""0002 — example incremental migration: composite indices for scanner result
lookups and enabled-alert scans.

Demonstrates the required practice: every schema change ships as a reviewed,
reversible migration — never by editing the baseline.
"""
from alembic import op

revision = "0002_scan_alert_indices"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_scanner_results_run_config", "scanner_results", ["config_id", "run_at"])
    op.create_index("ix_alerts_symbol_enabled", "alerts", ["symbol", "enabled"])


def downgrade() -> None:
    op.drop_index("ix_alerts_symbol_enabled", table_name="alerts")
    op.drop_index("ix_scanner_results_run_config", table_name="scanner_results")
