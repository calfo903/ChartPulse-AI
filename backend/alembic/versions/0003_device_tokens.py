"""0003 — device tokens for FCM push (v1.1).

Reviewed, reversible migration: adds the device_tokens table used by the
push registration endpoint and the alert dispatcher.

The 0001 baseline is generated from the current SQLAlchemy metadata, so a
FRESH database already contains this table when the baseline is created;
the existence guard makes this migration correct for both fresh databases
and databases created at an older baseline (the real upgrade path).
"""
import sqlalchemy
from alembic import op
import sqlalchemy as sa

revision = "0003_device_tokens"
down_revision = "0002_scan_alert_indices"
branch_labels = None
depends_on = None


def _has_table(bind, name: str) -> bool:
    return sqlalchemy.inspect(bind).has_table(name)


def upgrade() -> None:
    bind = op.get_bind()
    if _has_table(bind, "device_tokens"):
        return
    op.create_table(
        "device_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("token", sa.String(length=4096), nullable=False),
        sa.Column("platform", sa.String(length=8), nullable=False, server_default="android"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "token", name="uq_device_tokens_user_token"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    if not _has_table(bind, "device_tokens"):
        return
    op.drop_table("device_tokens")
