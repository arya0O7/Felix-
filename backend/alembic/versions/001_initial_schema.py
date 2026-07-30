"""Initial schema — all Hermes X tables including Phase 18 Knowledge Graph.

Revision ID: 001_initial
Revises:
Create Date: 2026-07-20
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON

# revision identifiers
revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Market Data ---
    op.create_table(
        "candles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Float(), nullable=False),
        sa.Column("high", sa.Float(), nullable=False),
        sa.Column("low", sa.Float(), nullable=False),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("provider", sa.String(32), nullable=False, server_default="mt5"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("symbol", "timeframe", "timestamp", name="uq_candle_symbol_tf_ts"),
    )
    op.create_index("ix_candle_symbol_tf_ts", "candles", ["symbol", "timeframe", "timestamp"])
    op.create_index("ix_candle_symbol_tf", "candles", ["symbol", "timeframe"])
    op.create_index("ix_candle_timestamp", "candles", ["timestamp"])

    # --- Market Structure ---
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
        "structure_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("trend", sa.String(16), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "bos_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "choch_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("previous_trend", sa.String(16), nullable=False),
        sa.Column("new_trend", sa.String(16), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Smart Money ---
    op.create_table(
        "order_blocks",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("price_top", sa.Float(), nullable=False),
        sa.Column("price_bottom", sa.Float(), nullable=False),
        sa.Column("freshness", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "fair_value_gaps",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("top_price", sa.Float(), nullable=False),
        sa.Column("bottom_price", sa.Float(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "liquidity_levels",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("touch_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "liquidity_sweeps",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "supply_demand_zones",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("zone_type", sa.String(16), nullable=False),
        sa.Column("freshness", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "breaker_blocks",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("mitigated", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "smart_money_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("active_order_blocks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active_fvgs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active_liquidity_levels", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Market Context ---
    op.create_table(
        "market_context_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("regime", sa.String(32), nullable=False),
        sa.Column("session", sa.String(32), nullable=False),
        sa.Column("volatility", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Evidence ---
    op.create_table(
        "evidence_items",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("strength", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_evidence_symbol_tf_ts", "evidence_items", ["symbol", "timeframe", "timestamp"])
    op.create_index("ix_evidence_category_active", "evidence_items", ["category", "active"])

    op.create_table(
        "evidence_timeline",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("evidence_id", sa.String(64), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_timeline_evidence_id", "evidence_timeline", ["evidence_id"])
    op.create_index("ix_timeline_symbol_ts", "evidence_timeline", ["symbol", "timestamp"])

    op.create_table(
        "composite_evidence_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("bullish_score", sa.Integer(), nullable=False),
        sa.Column("bearish_score", sa.Integer(), nullable=False),
        sa.Column("neutral_score", sa.Integer(), nullable=False),
        sa.Column("active_evidence", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_comp_evidence_symbol_tf_ts", "composite_evidence_snapshots", ["symbol", "timeframe", "timestamp"])

    op.create_table(
        "evidence_weight_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("market_structure", sa.Float(), nullable=False, server_default="0.25"),
        sa.Column("smart_money", sa.Float(), nullable=False, server_default="0.30"),
        sa.Column("market_context", sa.Float(), nullable=False, server_default="0.20"),
        sa.Column("indicators", sa.Float(), nullable=False, server_default="0.15"),
        sa.Column("participation", sa.Float(), nullable=False, server_default="0.10"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Scenarios ---
    op.create_table(
        "scenarios",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("title", sa.String(128), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("probability", sa.Float(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "scenario_timeline",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scenario_id", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scenario_timeline_id", "scenario_timeline", ["scenario_id"])

    op.create_table(
        "scenario_conflicts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scenario_a_id", sa.String(64), nullable=False),
        sa.Column("scenario_b_id", sa.String(64), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Decision ---
    op.create_table(
        "decisions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("lifecycle_status", sa.String(32), nullable=False, index=True),
        sa.Column("selected_scenario", sa.String(128), nullable=True),
        sa.Column("opportunity_score", sa.Float(), nullable=False),
        sa.Column("decision_confidence", sa.Integer(), nullable=False),
        sa.Column("supporting_evidence_count", sa.Integer(), nullable=False),
        sa.Column("conflicting_evidence_count", sa.Integer(), nullable=False),
        sa.Column("summary", sa.String(512), nullable=False),
        sa.Column("explanation", JSON(), nullable=False),
        sa.Column("rejected_scenarios", JSON(), nullable=False),
        sa.Column("score_breakdown", JSON(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "decision_timeline",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("old_status", sa.String(32), nullable=True),
        sa.Column("new_status", sa.String(32), nullable=False),
        sa.Column("old_score", sa.Float(), nullable=True),
        sa.Column("new_score", sa.Float(), nullable=False),
        sa.Column("reason", sa.String(256), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "trade_candidates",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("scenario_title", sa.String(128), nullable=False),
        sa.Column("entry_zone", sa.String(128), nullable=False),
        sa.Column("invalidation_price", sa.Float(), nullable=True),
        sa.Column("target_price", sa.Float(), nullable=True),
        sa.Column("risk_reward_ratio", sa.Float(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "decision_policy_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("min_opportunity_score", sa.Float(), nullable=False),
        sa.Column("min_scenario_probability", sa.Float(), nullable=False),
        sa.Column("min_evidence_confidence", sa.Integer(), nullable=False),
        sa.Column("max_conflicting_evidence", sa.Integer(), nullable=False),
        sa.Column("max_scenario_age_hours", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    # --- Risk ---
    op.create_table(
        "risk_policies",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("is_active", sa.Boolean(), default=True, index=True),
        sa.Column("max_daily_loss_pct", sa.Float(), server_default="2.0"),
        sa.Column("max_weekly_loss_pct", sa.Float(), server_default="5.0"),
        sa.Column("max_monthly_loss_pct", sa.Float(), server_default="10.0"),
        sa.Column("max_account_exposure_pct", sa.Float(), server_default="10.0"),
        sa.Column("max_simultaneous_positions", sa.Integer(), server_default="5"),
        sa.Column("max_position_risk_pct", sa.Float(), server_default="1.0"),
        sa.Column("min_reward_risk_ratio", sa.Float(), server_default="1.5"),
        sa.Column("max_spread_pips", sa.Float(), server_default="2.0"),
        sa.Column("max_slippage_pips", sa.Float(), server_default="1.0"),
        sa.Column("max_correlation", sa.Float(), server_default="0.7"),
        sa.Column("news_blackout_minutes_before", sa.Integer(), server_default="30"),
        sa.Column("news_blackout_minutes_after", sa.Integer(), server_default="30"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "risk_approvals",
        sa.Column("approval_id", sa.String(), primary_key=True, index=True),
        sa.Column("trade_candidate_id", sa.String(), nullable=False, index=True),
        sa.Column("symbol", sa.String(), nullable=False, index=True),
        sa.Column("status", sa.String(), nullable=False, index=True),
        sa.Column("overall_risk_score", sa.Float(), nullable=False),
        sa.Column("approved_position_size", sa.Float(), nullable=False),
        sa.Column("maximum_allowed_risk", sa.Float(), nullable=False),
        sa.Column("conditions", JSON(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "committee_votes",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("approval_id", sa.String(), sa.ForeignKey("risk_approvals.approval_id", ondelete="CASCADE"), index=True),
        sa.Column("committee", sa.String(), nullable=False, index=True),
        sa.Column("vote", sa.String(), nullable=False, index=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
    )

    # --- Strategy ---
    op.create_table(
        "strategies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("candidate_id", sa.String(64), nullable=True, index=True),
        sa.Column("decision_id", sa.String(64), nullable=True, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("timeframe", sa.String(16), nullable=False, index=True),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("strategy_type", sa.String(32), nullable=False, index=True),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("stop_loss", sa.Float(), nullable=False),
        sa.Column("take_profit_json", JSON(), nullable=False, server_default="[]"),
        sa.Column("position_sizing_json", JSON(), nullable=False, server_default="{}"),
        sa.Column("execution_rules_json", JSON(), nullable=False, server_default="[]"),
        sa.Column("score_breakdown_json", JSON(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("expected_duration_hours", sa.Float(), nullable=False, server_default="4.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "strategy_lifecycle_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("strategy_id", sa.String(64), nullable=False, index=True),
        sa.Column("status_from", sa.String(32), nullable=True),
        sa.Column("status_to", sa.String(32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("details_json", JSON(), nullable=False, server_default="{}"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
    )

    # --- Digital Twin ---
    op.create_table(
        "digital_twin_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("strategy_id", sa.String(64), nullable=False, index=True),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "digital_twin_reports",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("report_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("run_id", sa.String(64), nullable=False, index=True),
        sa.Column("strategy_id", sa.String(64), nullable=False, index=True),
        sa.Column("expected_return", sa.Float(), nullable=False),
        sa.Column("robustness", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Audit ---
    op.create_table(
        "audit_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("decision_story", sa.Text(), nullable=False),
        sa.Column("trace_complete", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "decision_traces",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("trace_json", JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "timeline_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_type", sa.String(32), nullable=False, index=True),
        sa.Column("entity_id", sa.String(64), nullable=False, index=True),
        sa.Column("data_json", JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "configuration_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("config_json", JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "trade_stories",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("story", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Paper Trading ---
    op.create_table(
        "paper_orders",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("strategy_id", sa.String(64), nullable=False, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("side", sa.String(16), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("slippage", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "paper_positions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("side", sa.String(16), nullable=False),
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("pnl", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("is_open", sa.Boolean(), nullable=False, server_default="true", index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "virtual_account_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("balance", sa.Float(), nullable=False),
        sa.Column("equity", sa.Float(), nullable=False),
        sa.Column("open_positions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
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
        "paper_performance",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("metric_name", sa.String(64), nullable=False, index=True),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "feature_flags",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("flag_name", sa.String(64), unique=True, nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Execution ---
    op.create_table(
        "execution_orders",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("idempotency_key", sa.String(128), unique=True, nullable=False, index=True),
        sa.Column("broker_type", sa.String(32), nullable=False, server_default="MT5"),
        sa.Column("broker_ticket", sa.Integer(), nullable=True, index=True),
        sa.Column("strategy_id", sa.String(64), nullable=False, index=True),
        sa.Column("decision_id", sa.String(64), nullable=False, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("side", sa.String(16), nullable=False),
        sa.Column("order_type", sa.String(32), nullable=False),
        sa.Column("requested_price", sa.Float(), nullable=False),
        sa.Column("filled_price", sa.Float(), nullable=True),
        sa.Column("quantity_lots", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("stop_loss", sa.Float(), nullable=True),
        sa.Column("take_profit", sa.Float(), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="Submitted", index=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "execution_positions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("position_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("broker_ticket", sa.Integer(), nullable=False, index=True),
        sa.Column("broker_type", sa.String(32), nullable=False, server_default="MT5"),
        sa.Column("order_id", sa.String(64), nullable=False, index=True),
        sa.Column("symbol", sa.String(32), nullable=False, index=True),
        sa.Column("side", sa.String(16), nullable=False),
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("current_price", sa.Float(), nullable=False),
        sa.Column("quantity_lots", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("stop_loss", sa.Float(), nullable=True),
        sa.Column("take_profit", sa.Float(), nullable=True),
        sa.Column("unrealized_pnl_usd", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("is_open", sa.Boolean(), nullable=False, server_default="true", index=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "broker_response_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(64), nullable=False, index=True),
        sa.Column("broker_type", sa.String(32), nullable=False),
        sa.Column("response_code", sa.Integer(), nullable=False),
        sa.Column("response_json", JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "execution_error_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(64), nullable=False, index=True),
        sa.Column("error_type", sa.String(64), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column("stack_trace", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "sync_history_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("broker_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("broker_positions_count", sa.Integer(), nullable=False),
        sa.Column("local_positions_count", sa.Integer(), nullable=False),
        sa.Column("mismatches_detected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reconciled_at", sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
    )

    # --- Replay ---
    op.create_table(
        "datasets",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(128), unique=True, nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("candle_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "dataset_candles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.Integer(), sa.ForeignKey("datasets.id", ondelete="CASCADE"), index=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Float(), nullable=False),
        sa.Column("high", sa.Float(), nullable=False),
        sa.Column("low", sa.Float(), nullable=False),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Float(), nullable=False, server_default="0.0"),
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
        "replay_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(64), nullable=False, index=True),
        sa.Column("candle_index", sa.Integer(), nullable=False),
        sa.Column("state_json", JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )

    # --- Mission Control ---
    op.create_table(
        "system_alerts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("severity", sa.String(16), nullable=False, index=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "config_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scope", sa.String(32), nullable=False, index=True),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("config_json", JSON(), nullable=False),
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
        "report_metadata",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("report_type", sa.String(32), nullable=False, index=True),
        sa.Column("date_range", JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "dashboard_layouts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("layout_json", JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- Research ---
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
        "benchmarks",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.String(64), nullable=False, index=True),
        sa.Column("metric_name", sa.String(64), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=False),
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
        "knowledge_base",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("category", sa.String(32), nullable=False, index=True),
        sa.Column("tags", JSON(), nullable=False, server_default="[]"),
        sa.Column("content", sa.Text(), nullable=False),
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

    # --- Phase 18: Knowledge Graph ---
    op.create_table(
        "graph_nodes",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("node_type", sa.String(64), nullable=False),
        sa.Column("label", sa.String(256), nullable=False),
        sa.Column("domain", sa.String(64), nullable=False),
        sa.Column("properties", JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.create_index("ix_graph_nodes_type", "graph_nodes", ["node_type"])
    op.create_index("ix_graph_nodes_domain", "graph_nodes", ["domain"])
    op.create_index("ix_graph_nodes_props", "graph_nodes", ["properties"], postgresql_using="gin")
    op.create_index("ix_graph_nodes_active", "graph_nodes", ["is_active"], postgresql_where="is_active = TRUE")

    op.create_table(
        "graph_relationships",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("source_node_id", sa.String(64), nullable=False),
        sa.Column("target_node_id", sa.String(64), nullable=False),
        sa.Column("relationship_type", sa.String(64), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("properties", JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.create_index("ix_graph_rel_source", "graph_relationships", ["source_node_id"])
    op.create_index("ix_graph_rel_target", "graph_relationships", ["target_node_id"])
    op.create_index("ix_graph_rel_type", "graph_relationships", ["relationship_type"])
    op.create_index("ix_graph_rel_active", "graph_relationships", ["is_active"], postgresql_where="is_active = TRUE")
    op.create_index(
        "ix_graph_rel_unique",
        "graph_relationships",
        ["source_node_id", "target_node_id", "relationship_type"],
        unique=True,
        postgresql_where="is_active = TRUE",
    )

    op.create_table(
        "graph_relationship_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("relationship_id", sa.String(64), nullable=False),
        sa.Column("source_node_id", sa.String(64), nullable=False),
        sa.Column("target_node_id", sa.String(64), nullable=False),
        sa.Column("relationship_type", sa.String(64), nullable=False),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("properties_snapshot", JSON(), nullable=False, server_default="{}"),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_graph_rel_hist_changed", "graph_relationship_history", ["changed_at"])
    op.create_index("ix_graph_rel_hist_rel_id", "graph_relationship_history", ["relationship_id"])

    op.create_table(
        "graph_metadata",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.String(128), unique=True, nullable=False),
        sa.Column("value", JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "graph_query_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("query_id", sa.String(64), unique=True, nullable=False),
        sa.Column("query_type", sa.String(32), nullable=False),
        sa.Column("query_params", JSON(), nullable=False),
        sa.Column("result_summary", JSON(), nullable=False),
        sa.Column("result_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_graph_query_type", "graph_query_history", ["query_type"])
    op.create_index("ix_graph_query_created", "graph_query_history", ["created_at"])


def downgrade() -> None:
    # Drop in reverse order
    op.drop_table("graph_query_history")
    op.drop_table("graph_metadata")
    op.drop_table("graph_relationship_history")
    op.drop_table("graph_relationships")
    op.drop_table("graph_nodes")
    op.drop_table("promotion_records")
    op.drop_table("knowledge_base")
    op.drop_table("ai_observations")
    op.drop_table("benchmarks")
    op.drop_table("experiments")
    op.drop_table("dashboard_layouts")
    op.drop_table("report_metadata")
    op.drop_table("users")
    op.drop_table("config_versions")
    op.drop_table("system_alerts")
    op.drop_table("replay_snapshots")
    op.drop_table("simulation_journals")
    op.drop_table("dataset_candles")
    op.drop_table("datasets")
    op.drop_table("sync_history_logs")
    op.drop_table("execution_error_logs")
    op.drop_table("broker_response_logs")
    op.drop_table("execution_positions")
    op.drop_table("execution_orders")
    op.drop_table("feature_flags")
    op.drop_table("paper_performance")
    op.drop_table("trade_journals")
    op.drop_table("virtual_account_snapshots")
    op.drop_table("paper_positions")
    op.drop_table("paper_orders")
    op.drop_table("trade_stories")
    op.drop_table("configuration_snapshots")
    op.drop_table("timeline_events")
    op.drop_table("decision_traces")
    op.drop_table("audit_records")
    op.drop_table("digital_twin_reports")
    op.drop_table("digital_twin_runs")
    op.drop_table("strategy_lifecycle_events")
    op.drop_table("strategies")
    op.drop_table("committee_votes")
    op.drop_table("risk_approvals")
    op.drop_table("risk_policies")
    op.drop_table("decision_policy_configs")
    op.drop_table("trade_candidates")
    op.drop_table("decision_timeline")
    op.drop_table("decisions")
    op.drop_table("scenario_conflicts")
    op.drop_table("scenario_timeline")
    op.drop_table("scenarios")
    op.drop_table("evidence_weight_configs")
    op.drop_table("composite_evidence_snapshots")
    op.drop_table("evidence_timeline")
    op.drop_table("evidence_items")
    op.drop_table("market_context_snapshots")
    op.drop_table("smart_money_snapshots")
    op.drop_table("breaker_blocks")
    op.drop_table("supply_demand_zones")
    op.drop_table("liquidity_sweeps")
    op.drop_table("liquidity_levels")
    op.drop_table("fair_value_gaps")
    op.drop_table("order_blocks")
    op.drop_table("choch_events")
    op.drop_table("bos_events")
    op.drop_table("structure_snapshots")
    op.drop_table("swing_points")
    op.drop_table("candles")
