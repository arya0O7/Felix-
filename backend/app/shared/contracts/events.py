"""Centralized Domain Event Definitions.

Provides event types and event payload schemas across all engines.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DomainEventType:
    """Constants for all domain event types in Hermes X."""

    # Market Data Events
    NEW_CANDLE = "market_data.new_candle"
    SYMBOL_LIST_UPDATED = "market_data.symbol_list_updated"
    PROVIDER_STATUS_CHANGED = "market_data.provider_status_changed"
    DOWNLOAD_COMPLETED = "market_data.download_completed"

    # Market Structure Events (Phase 2)
    STRUCTURE_UPDATED = "structure.updated"
    BOS_DETECTED = "structure.bos_detected"
    CHOCH_DETECTED = "structure.choch_detected"
    TREND_CHANGED = "structure.trend_changed"

    # Smart Money Events (Phase 3)
    SMART_MONEY_UPDATED = "smart_money.updated"
    LIQUIDITY_SWEEP = "smart_money.liquidity_sweep"
    ORDER_BLOCK_CREATED = "smart_money.order_block_created"
    ORDER_BLOCK_INVALIDATED = "smart_money.order_block_invalidated"
    FVG_CREATED = "smart_money.fvg_created"
    FVG_FILLED = "smart_money.fvg_filled"
    SUPPLY_DEMAND_UPDATED = "smart_money.supply_demand_updated"

    # Market Context Events (Phase 4)
    MARKET_CONTEXT_UPDATED = "market_context.updated"
    REGIME_CHANGED = "market_context.regime_changed"
    SESSION_CHANGED = "market_context.session_changed"
    VOLATILITY_CHANGED = "market_context.volatility_changed"

    # Evidence Events (Phase 5)
    EVIDENCE_UPDATED = "evidence.updated"
    EVIDENCE_CREATED = "evidence.created"
    EVIDENCE_EXPIRED = "evidence.expired"

    # Scenario Events (Phase 6)
    SCENARIO_CREATED = "scenario.created"
    SCENARIO_UPDATED = "scenario.updated"
    SCENARIO_CONFIRMED = "scenario.confirmed"
    SCENARIO_INVALIDATED = "scenario.invalidated"
    SCENARIO_EXPIRED = "scenario.expired"

    # Decision Events (Phase 7)
    DECISION_CREATED = "decision.created"
    DECISION_UPDATED = "decision.updated"
    DECISION_WITHDRAWN = "decision.withdrawn"
    TRADE_CANDIDATE_CREATED = "trade_candidate.created"

    # Risk Events (Phase 8)
    TRADE_APPROVED = "risk.trade_approved"
    TRADE_REJECTED = "risk.trade_rejected"
    RISK_POLICY_TRIGGERED = "risk.policy_triggered"

    # Strategy Events (Phase 10)
    STRATEGY_CREATED = "strategy.created"
    STRATEGY_UPDATED = "strategy.updated"
    STRATEGY_CANCELLED = "strategy.cancelled"
    STRATEGY_COMPLETED = "strategy.completed"
    STRATEGY_EXPIRED = "strategy.expired"

    # Digital Twin Events (Phase 11)
    DIGITAL_TWIN_COMPLETED = "digital_twin.completed"
    DIGITAL_TWIN_FAILED = "digital_twin.failed"

    # Audit Events (Phase 12)
    AUDIT_RECORD_CREATED = "audit.record_created"
    AUDIT_TRACE_COMPLETED = "audit.trace_completed"

    # Paper Trading & Feature Flags Events (Phase 13)
    PAPER_ORDER_CREATED = "paper.order_created"
    PAPER_ORDER_FILLED = "paper.order_filled"
    PAPER_POSITION_OPENED = "paper.position_opened"
    PAPER_POSITION_CLOSED = "paper.position_closed"
    FEATURE_FLAG_UPDATED = "feature_flag.updated"

    # Execution Engine Events (Phase 14)
    EXECUTION_PLAN_APPROVED = "execution.plan_approved"
    ORDER_SUBMITTED = "execution.order_submitted"
    ORDER_FILLED = "execution.order_filled"
    ORDER_REJECTED = "execution.order_rejected"
    POSITION_OPENED = "execution.position_opened"
    POSITION_CLOSED = "execution.position_closed"
    EXECUTION_FAILED = "execution.failed"

    # Mission Control Events (Phase 16)
    SYSTEM_ALERT_RAISED = "system.alert_raised"
    SYSTEM_ALERT_ACKNOWLEDGED = "system.alert_acknowledged"
    CONFIG_CHANGED = "config.changed"
    CONFIG_ROLLED_BACK = "config.rolled_back"
    REPORT_GENERATED = "report.generated"

    # AI Research Platform Events (Phase 17)
    EXPERIMENT_CREATED = "research.experiment_created"
    EXPERIMENT_COMPLETED = "research.experiment_completed"
    RESEARCH_OBSERVATION_GENERATED = "research.observation_generated"
    PROMOTION_REQUESTED = "research.promotion_requested"
    PROMOTION_APPROVED = "research.promotion_approved"


class EventPayload(BaseModel):
    """Base event payload contract."""

    model_config = ConfigDict(frozen=True)

    event_type: str
    symbol: str
    timeframe: str
    data: dict[str, Any] = Field(default_factory=dict)
