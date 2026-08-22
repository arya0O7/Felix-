"""Align database schema with current ORM models.

Revision ID: 002_align_models
Revises: 001_initial
Create Date: 2026-08-22

001_initial_schema.py was hand-written and drifted from the ORM models in
app/models/. This revision creates the 25 tables that exist in the models
but were never created by 001. It is intentionally non-destructive: the 12
legacy tables from 001 that no longer map to any model (e.g.
``timeline_events`` vs ``audit_timeline_events``, ``users`` vs
``system_users``) are left in place for a future cleanup migration.

Generated with Alembic autogenerate against ``app.models.Base.metadata``
(comparison scoped to the missing tables).
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers
revision = "002_align_models"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('ai_research_observations',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('observation_id', sa.String(length=64), nullable=False),
    sa.Column('experiment_id', sa.String(length=64), nullable=True),
    sa.Column('category', sa.String(length=64), nullable=False),
    sa.Column('insight', sa.Text(), nullable=False),
    sa.Column('recommendation', sa.Text(), nullable=False),
    sa.Column('confidence_score', sa.Float(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ai_research_observations_category'), 'ai_research_observations', ['category'], unique=False)
    op.create_index(op.f('ix_ai_research_observations_created_at'), 'ai_research_observations', ['created_at'], unique=False)
    op.create_index(op.f('ix_ai_research_observations_experiment_id'), 'ai_research_observations', ['experiment_id'], unique=False)
    op.create_index(op.f('ix_ai_research_observations_observation_id'), 'ai_research_observations', ['observation_id'], unique=True)
    op.create_table('audit_timeline_events',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('event_id', sa.String(length=64), nullable=False),
    sa.Column('engine', sa.String(length=64), nullable=False),
    sa.Column('event_type', sa.String(length=64), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('duration_ms', sa.Float(), nullable=False),
    sa.Column('version', sa.String(length=32), nullable=False),
    sa.Column('input_references_json', sa.JSON(), nullable=False),
    sa.Column('output_references_json', sa.JSON(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_timeline_events_engine'), 'audit_timeline_events', ['engine'], unique=False)
    op.create_index(op.f('ix_audit_timeline_events_event_id'), 'audit_timeline_events', ['event_id'], unique=True)
    op.create_index(op.f('ix_audit_timeline_events_event_type'), 'audit_timeline_events', ['event_type'], unique=False)
    op.create_index(op.f('ix_audit_timeline_events_timestamp'), 'audit_timeline_events', ['timestamp'], unique=False)
    op.create_table('benchmark_comparisons',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('benchmark_id', sa.String(length=64), nullable=False),
    sa.Column('experiment_id_a', sa.String(length=64), nullable=False),
    sa.Column('experiment_id_b', sa.String(length=64), nullable=False),
    sa.Column('sharpe_diff', sa.Float(), nullable=False),
    sa.Column('win_rate_diff_pct', sa.Float(), nullable=False),
    sa.Column('p_value', sa.Float(), nullable=False),
    sa.Column('statistically_significant', sa.Boolean(), nullable=False),
    sa.Column('winner_experiment_id', sa.String(length=64), nullable=False),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_benchmark_comparisons_benchmark_id'), 'benchmark_comparisons', ['benchmark_id'], unique=True)
    op.create_index(op.f('ix_benchmark_comparisons_created_at'), 'benchmark_comparisons', ['created_at'], unique=False)
    op.create_index(op.f('ix_benchmark_comparisons_experiment_id_a'), 'benchmark_comparisons', ['experiment_id_a'], unique=False)
    op.create_index(op.f('ix_benchmark_comparisons_experiment_id_b'), 'benchmark_comparisons', ['experiment_id_b'], unique=False)
    op.create_table('bond_yields',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('country', sa.String(length=16), nullable=False),
    sa.Column('tenor', sa.String(length=8), nullable=False),
    sa.Column('yield_value', sa.Float(), nullable=False),
    sa.Column('change_bps', sa.Float(), nullable=True),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_bond_country_ts', 'bond_yields', ['country', 'timestamp'], unique=False)
    op.create_index(op.f('ix_bond_yields_country'), 'bond_yields', ['country'], unique=False)
    op.create_index(op.f('ix_bond_yields_source_id'), 'bond_yields', ['source_id'], unique=False)
    op.create_index(op.f('ix_bond_yields_timestamp'), 'bond_yields', ['timestamp'], unique=False)
    op.create_table('broker_connection_logs',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('state', sa.String(length=32), nullable=False),
    sa.Column('server', sa.String(length=64), nullable=False),
    sa.Column('login', sa.String(length=32), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('details', sa.JSON(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_broker_conn_ts', 'broker_connection_logs', ['timestamp'], unique=False)
    op.create_table('broker_order_sync',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('order_id', sa.String(length=64), nullable=False),
    sa.Column('broker_ticket', sa.BigInteger(), nullable=False),
    sa.Column('idempotency_key', sa.String(length=128), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('order_type', sa.String(length=32), nullable=False),
    sa.Column('volume', sa.Float(), nullable=False),
    sa.Column('price', sa.Float(), nullable=True),
    sa.Column('stop_loss', sa.Float(), nullable=True),
    sa.Column('take_profit', sa.Float(), nullable=True),
    sa.Column('status', sa.String(length=32), nullable=False),
    sa.Column('hermes_verified', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_broker_order_sync_idempotency_key'), 'broker_order_sync', ['idempotency_key'], unique=True)
    op.create_index(op.f('ix_broker_order_sync_order_id'), 'broker_order_sync', ['order_id'], unique=True)
    op.create_index('ix_broker_sync_ticket', 'broker_order_sync', ['broker_ticket'], unique=False)
    op.create_table('broker_reconciliations',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('run_id', sa.String(length=64), nullable=False),
    sa.Column('hermes_positions', sa.Integer(), nullable=False),
    sa.Column('broker_positions', sa.Integer(), nullable=False),
    sa.Column('mismatches', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_broker_reconciliations_run_id'), 'broker_reconciliations', ['run_id'], unique=True)
    op.create_table('config_snapshots',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('snapshot_id', sa.String(length=64), nullable=False),
    sa.Column('configuration_version', sa.String(length=32), nullable=False),
    sa.Column('risk_limits_json', sa.JSON(), nullable=False),
    sa.Column('evidence_weights_json', sa.JSON(), nullable=False),
    sa.Column('strategy_config_json', sa.JSON(), nullable=False),
    sa.Column('digital_twin_config_json', sa.JSON(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_config_snapshots_snapshot_id'), 'config_snapshots', ['snapshot_id'], unique=True)
    op.create_table('cot_reports',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('report_date', sa.String(length=16), nullable=False),
    sa.Column('long_positions', sa.Integer(), nullable=False),
    sa.Column('short_positions', sa.Integer(), nullable=False),
    sa.Column('net_positions', sa.Integer(), nullable=False),
    sa.Column('change_long', sa.Integer(), nullable=True),
    sa.Column('change_short', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_cot_reports_source_id'), 'cot_reports', ['source_id'], unique=False)
    op.create_index(op.f('ix_cot_reports_symbol'), 'cot_reports', ['symbol'], unique=False)
    op.create_index('ix_cot_symbol_ts', 'cot_reports', ['symbol', 'report_date'], unique=False)
    op.create_table('economic_events',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('currency', sa.String(length=16), nullable=False),
    sa.Column('event_name', sa.String(length=256), nullable=False),
    sa.Column('event_time', sa.DateTime(timezone=True), nullable=False),
    sa.Column('impact_level', sa.String(length=16), nullable=False),
    sa.Column('previous_value', sa.String(length=64), nullable=True),
    sa.Column('forecast_value', sa.String(length=64), nullable=True),
    sa.Column('actual_value', sa.String(length=64), nullable=True),
    sa.Column('category', sa.String(length=32), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('is_high_impact', sa.Boolean(), nullable=False),
    sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('normalized_data', sa.JSON(), nullable=False),
    sa.Column('source_raw', sa.JSON(), nullable=False),
    sa.Column('validation_status', sa.String(length=16), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_econ_event_currency', 'economic_events', ['currency'], unique=False)
    op.create_index('ix_econ_event_impact', 'economic_events', ['impact_level'], unique=False)
    op.create_index('ix_econ_event_scheduled', 'economic_events', ['scheduled_at'], unique=False)
    op.create_index('ix_econ_event_time', 'economic_events', ['event_time'], unique=False)
    op.create_index(op.f('ix_economic_events_currency'), 'economic_events', ['currency'], unique=False)
    op.create_index(op.f('ix_economic_events_event_time'), 'economic_events', ['event_time'], unique=False)
    op.create_index(op.f('ix_economic_events_is_high_impact'), 'economic_events', ['is_high_impact'], unique=False)
    op.create_index(op.f('ix_economic_events_scheduled_at'), 'economic_events', ['scheduled_at'], unique=False)
    op.create_index(op.f('ix_economic_events_source_id'), 'economic_events', ['source_id'], unique=False)
    op.create_table('intelligence_sources',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('name', sa.String(length=128), nullable=False),
    sa.Column('source_type', sa.String(length=32), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('config_json', sa.JSON(), nullable=False),
    sa.Column('last_fetch_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_success_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error_count', sa.Integer(), nullable=False),
    sa.Column('health_status', sa.String(length=16), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_intelligence_sources_is_active'), 'intelligence_sources', ['is_active'], unique=False)
    op.create_index(op.f('ix_intelligence_sources_source_type'), 'intelligence_sources', ['source_type'], unique=False)
    op.create_table('intelligence_validation_logs',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('record_id', sa.String(length=64), nullable=False),
    sa.Column('record_type', sa.String(length=32), nullable=False),
    sa.Column('status', sa.String(length=16), nullable=False),
    sa.Column('errors', sa.JSON(), nullable=False),
    sa.Column('warnings', sa.JSON(), nullable=False),
    sa.Column('validated_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_intel_val_source', 'intelligence_validation_logs', ['source_id'], unique=False)
    op.create_index('ix_intel_val_time', 'intelligence_validation_logs', ['validated_at'], unique=False)
    op.create_index(op.f('ix_intelligence_validation_logs_record_id'), 'intelligence_validation_logs', ['record_id'], unique=False)
    op.create_index(op.f('ix_intelligence_validation_logs_source_id'), 'intelligence_validation_logs', ['source_id'], unique=False)
    op.create_table('knowledge_articles',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('article_id', sa.String(length=64), nullable=False),
    sa.Column('title', sa.String(length=128), nullable=False),
    sa.Column('category', sa.String(length=64), nullable=False),
    sa.Column('content_markdown', sa.Text(), nullable=False),
    sa.Column('tags_json', sa.JSON(), nullable=False),
    sa.Column('author', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_knowledge_articles_article_id'), 'knowledge_articles', ['article_id'], unique=True)
    op.create_index(op.f('ix_knowledge_articles_category'), 'knowledge_articles', ['category'], unique=False)
    op.create_index(op.f('ix_knowledge_articles_created_at'), 'knowledge_articles', ['created_at'], unique=False)
    op.create_table('market_statuses',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('exchange', sa.String(length=32), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('status_date', sa.String(length=16), nullable=False),
    sa.Column('is_open', sa.Boolean(), nullable=False),
    sa.Column('reason', sa.String(length=256), nullable=True),
    sa.Column('open_time', sa.String(length=8), nullable=True),
    sa.Column('close_time', sa.String(length=8), nullable=True),
    sa.Column('is_holiday', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_market_statuses_exchange'), 'market_statuses', ['exchange'], unique=False)
    op.create_index(op.f('ix_market_statuses_source_id'), 'market_statuses', ['source_id'], unique=False)
    op.create_index(op.f('ix_market_statuses_symbol'), 'market_statuses', ['symbol'], unique=False)
    op.create_index('ix_mkt_status_date', 'market_statuses', ['status_date'], unique=False)
    op.create_index('ix_mkt_status_exchange', 'market_statuses', ['exchange'], unique=False)
    op.create_table('paper_performance_metrics',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('total_trades', sa.Integer(), nullable=False),
    sa.Column('winning_trades', sa.Integer(), nullable=False),
    sa.Column('losing_trades', sa.Integer(), nullable=False),
    sa.Column('win_rate', sa.Float(), nullable=False),
    sa.Column('profit_factor', sa.Float(), nullable=False),
    sa.Column('expectancy_r', sa.Float(), nullable=False),
    sa.Column('average_reward_risk', sa.Float(), nullable=False),
    sa.Column('sharpe_ratio', sa.Float(), nullable=False),
    sa.Column('sortino_ratio', sa.Float(), nullable=False),
    sa.Column('max_drawdown_pct', sa.Float(), nullable=False),
    sa.Column('consecutive_wins', sa.Integer(), nullable=False),
    sa.Column('consecutive_losses', sa.Integer(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_paper_performance_metrics_updated_at'), 'paper_performance_metrics', ['updated_at'], unique=False)
    op.create_table('promotion_history',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('promotion_id', sa.String(length=64), nullable=False),
    sa.Column('experiment_id', sa.String(length=64), nullable=False),
    sa.Column('current_stage', sa.String(length=32), nullable=False),
    sa.Column('next_stage', sa.String(length=32), nullable=False),
    sa.Column('approved_by', sa.String(length=64), nullable=False),
    sa.Column('comments', sa.Text(), nullable=False),
    sa.Column('promoted_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_promotion_history_experiment_id'), 'promotion_history', ['experiment_id'], unique=False)
    op.create_index(op.f('ix_promotion_history_promoted_at'), 'promotion_history', ['promoted_at'], unique=False)
    op.create_index(op.f('ix_promotion_history_promotion_id'), 'promotion_history', ['promotion_id'], unique=True)
    op.create_table('regime_history',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('timeframe', sa.String(length=16), nullable=False),
    sa.Column('regime', sa.String(length=32), nullable=False),
    sa.Column('confidence', sa.Integer(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_regime_symbol_tf_ts', 'regime_history', ['symbol', 'timeframe', 'timestamp'], unique=False)
    op.create_table('research_experiments',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('experiment_id', sa.String(length=64), nullable=False),
    sa.Column('title', sa.String(length=128), nullable=False),
    sa.Column('hypothesis', sa.Text(), nullable=False),
    sa.Column('category', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=32), nullable=False),
    sa.Column('parameters_json', sa.JSON(), nullable=False),
    sa.Column('results_json', sa.JSON(), nullable=True),
    sa.Column('author', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_research_experiments_category'), 'research_experiments', ['category'], unique=False)
    op.create_index(op.f('ix_research_experiments_created_at'), 'research_experiments', ['created_at'], unique=False)
    op.create_index(op.f('ix_research_experiments_experiment_id'), 'research_experiments', ['experiment_id'], unique=True)
    op.create_index(op.f('ix_research_experiments_status'), 'research_experiments', ['status'], unique=False)
    op.create_table('session_history',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('timeframe', sa.String(length=16), nullable=False),
    sa.Column('session', sa.String(length=32), nullable=False),
    sa.Column('expected_liquidity', sa.String(length=16), nullable=False),
    sa.Column('is_overlap', sa.Boolean(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_session_symbol_tf_ts', 'session_history', ['symbol', 'timeframe', 'timestamp'], unique=False)
    op.create_table('simulation_journal',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('entry_id', sa.String(length=64), nullable=False),
    sa.Column('replay_id', sa.String(length=64), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('engine_name', sa.String(length=64), nullable=False),
    sa.Column('event_type', sa.String(length=64), nullable=False),
    sa.Column('payload', sa.JSON(), nullable=False),
    sa.Column('processing_time_ms', sa.Float(), nullable=False),
    sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_simulation_journal_entry_id'), 'simulation_journal', ['entry_id'], unique=True)
    op.create_index(op.f('ix_simulation_journal_replay_id'), 'simulation_journal', ['replay_id'], unique=False)
    op.create_index(op.f('ix_simulation_journal_timestamp'), 'simulation_journal', ['timestamp'], unique=False)
    op.create_table('swings',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('timeframe', sa.String(length=16), nullable=False),
    sa.Column('swing_type', sa.String(length=8), nullable=False),
    sa.Column('level', sa.String(length=8), nullable=False),
    sa.Column('price', sa.Float(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('index_val', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_swings_symbol_tf_ts', 'swings', ['symbol', 'timeframe', 'timestamp'], unique=False)
    op.create_index('ix_swings_symbol_tf_type', 'swings', ['symbol', 'timeframe', 'swing_type'], unique=False)
    op.create_table('system_users',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.String(length=64), nullable=False),
    sa.Column('username', sa.String(length=64), nullable=False),
    sa.Column('email', sa.String(length=128), nullable=False),
    sa.Column('role', sa.String(length=32), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('email')
    )
    op.create_index(op.f('ix_system_users_user_id'), 'system_users', ['user_id'], unique=True)
    op.create_index(op.f('ix_system_users_username'), 'system_users', ['username'], unique=True)
    op.create_table('trade_journal_entries',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('entry_id', sa.String(length=64), nullable=False),
    sa.Column('position_id', sa.String(length=64), nullable=False),
    sa.Column('strategy_id', sa.String(length=64), nullable=False),
    sa.Column('decision_id', sa.String(length=64), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('side', sa.String(length=16), nullable=False),
    sa.Column('entry_price', sa.Float(), nullable=False),
    sa.Column('exit_price', sa.Float(), nullable=False),
    sa.Column('pnl_usd', sa.Float(), nullable=False),
    sa.Column('pnl_r', sa.Float(), nullable=False),
    sa.Column('duration_hours', sa.Float(), nullable=False),
    sa.Column('max_adverse_excursion_pips', sa.Float(), nullable=False),
    sa.Column('max_favorable_excursion_pips', sa.Float(), nullable=False),
    sa.Column('risk_approval_id', sa.String(length=64), nullable=True),
    sa.Column('digital_twin_report_id', sa.String(length=64), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_trade_journal_entries_closed_at'), 'trade_journal_entries', ['closed_at'], unique=False)
    op.create_index(op.f('ix_trade_journal_entries_decision_id'), 'trade_journal_entries', ['decision_id'], unique=False)
    op.create_index(op.f('ix_trade_journal_entries_entry_id'), 'trade_journal_entries', ['entry_id'], unique=True)
    op.create_index(op.f('ix_trade_journal_entries_position_id'), 'trade_journal_entries', ['position_id'], unique=False)
    op.create_index(op.f('ix_trade_journal_entries_strategy_id'), 'trade_journal_entries', ['strategy_id'], unique=False)
    op.create_table('volatility_indices',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source_id', sa.String(length=64), nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('value', sa.Float(), nullable=False),
    sa.Column('change_pct', sa.Float(), nullable=True),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_vix_symbol_ts', 'volatility_indices', ['symbol', 'timestamp'], unique=False)
    op.create_index(op.f('ix_volatility_indices_source_id'), 'volatility_indices', ['source_id'], unique=False)
    op.create_index(op.f('ix_volatility_indices_symbol'), 'volatility_indices', ['symbol'], unique=False)
    op.create_index(op.f('ix_volatility_indices_timestamp'), 'volatility_indices', ['timestamp'], unique=False)
    op.create_table('volatility_metrics',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('symbol', sa.String(length=32), nullable=False),
    sa.Column('timeframe', sa.String(length=16), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('regime', sa.String(length=16), nullable=False),
    sa.Column('atr_percentile', sa.Float(), nullable=False),
    sa.Column('is_expanding', sa.Boolean(), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_volatility_symbol_tf_ts', 'volatility_metrics', ['symbol', 'timeframe', 'timestamp'], unique=False)
    # ### end Alembic commands ###

def downgrade() -> None:
    """Drop the tables added by this revision, in reverse dependency order."""
    tables = [
        "ai_research_observations",
        "audit_timeline_events",
        "benchmark_comparisons",
        "bond_yields",
        "broker_connection_logs",
        "broker_order_sync",
        "broker_reconciliations",
        "config_snapshots",
        "cot_reports",
        "economic_events",
        "intelligence_sources",
        "intelligence_validation_logs",
        "knowledge_articles",
        "market_statuses",
        "paper_performance_metrics",
        "promotion_history",
        "regime_history",
        "research_experiments",
        "session_history",
        "simulation_journal",
        "swings",
        "system_users",
        "trade_journal_entries",
        "volatility_indices",
        "volatility_metrics",
    ]
    for table in reversed(tables):
        op.drop_table(table)
