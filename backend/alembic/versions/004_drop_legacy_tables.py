"""Drop legacy tables that no longer map to any ORM model.

Revision ID: 004_drop_legacy_tables
Revises: 003_auth_users
Create Date: 2026-08-22

001_initial_schema.py was hand-written and guessed at table names; twelve of
its tables were superseded by differently-named model tables (e.g.
``timeline_events`` -> ``audit_timeline_events``, ``users`` ->
``system_users``, ``swing_points`` -> ``swings``). The ORM never reads or
writes the old names, so dropping them loses nothing the application uses.
Verified: no foreign keys in 001 reference any of these tables.
The downgrade path recreates them verbatim from 001's definitions.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSON

# revision identifiers
revision = "004_drop_legacy_tables"
down_revision = "003_auth_users"
branch_labels = None
depends_on = None

LEGACY_TABLES = [
    "ai_observations",
    "benchmarks",
    "configuration_snapshots",
    "experiments",
    "knowledge_base",
    "paper_performance",
    "promotion_records",
    "simulation_journals",
    "swing_points",
    "timeline_events",
    "trade_journals",
    "users",]


def upgrade() -> None:
    """Drop the superseded legacy tables."""
    for table in LEGACY_TABLES:
        op.drop_table(table)


def downgrade() -> None:
    """Recreate the legacy tables exactly as 001 defined them."""
    op.create_table(
            "timeline_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_type", sa.String(32), nullable=False, index=True),
            sa.Column("entity_id", sa.String(64), nullable=False, index=True),
            sa.Column("data_json", JSON(), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        )
    op.create_table(
            "benchmarks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("experiment_id", sa.String(64), nullable=False, index=True),
            sa.Column("metric_name", sa.String(64), nullable=False),
            sa.Column("metric_value", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("username", sa.String(64), unique=True, nullable=False),
            sa.Column("role", sa.String(32), nullable=False, server_default="viewer"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "simulation_journals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_id", sa.String(64), nullable=False, index=True),
            sa.Column("event_type", sa.String(32), nullable=False),
            sa.Column("data_json", JSON(), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        )
    op.create_table(
            "swing_points",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("symbol", sa.String(32), nullable=False, index=True),
            sa.Column("timeframe", sa.String(16), nullable=False, index=True),
            sa.Column("swing_type", sa.String(16), nullable=False),
            sa.Column("price", sa.Float(), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "paper_performance",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("metric_name", sa.String(64), nullable=False, index=True),
            sa.Column("metric_value", sa.Float(), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        )
    op.create_table(
            "configuration_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("config_json", JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "experiments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("experiment_id", sa.String(64), unique=True, nullable=False, index=True),
            sa.Column("hypothesis", sa.Text(), nullable=False),
            sa.Column("category", sa.String(32), nullable=False, index=True),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "trade_journals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("position_id", sa.String(64), nullable=False, index=True),
            sa.Column("entry_notes", sa.Text(), nullable=True),
            sa.Column("exit_notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "ai_observations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("experiment_id", sa.String(64), nullable=False, index=True),
            sa.Column("observation", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "promotion_records",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("experiment_id", sa.String(64), nullable=False, index=True),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("approved_by", sa.String(64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_table(
            "knowledge_base",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("title", sa.String(256), nullable=False),
            sa.Column("category", sa.String(32), nullable=False, index=True),
            sa.Column("tags", JSON(), nullable=False, server_default="[]"),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
