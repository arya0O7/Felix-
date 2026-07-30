"""Shared Pydantic contracts for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class TraceStage(str, Enum):
    """10-Stage decision pipeline stages."""

    MARKET_DATA = "MarketData"
    STRUCTURE = "Structure"
    SMART_MONEY = "SmartMoney"
    CONTEXT = "Context"
    EVIDENCE = "Evidence"
    SCENARIO = "Scenario"
    DECISION = "Decision"
    STRATEGY = "Strategy"
    DIGITAL_TWIN = "DigitalTwin"
    RISK_COMMITTEE = "RiskCommittee"
    EXECUTION_APPROVAL = "ExecutionApproval"


class TraceStep(BaseModel):
    """Step in an end-to-end decision trace."""

    model_config = ConfigDict(frozen=True)

    stage: TraceStage | str = Field(..., description="Pipeline stage name")
    timestamp: datetime = Field(default_factory=clock.now)
    engine_name: str = Field(..., description="Engine responsible for this step")
    inputs: dict[str, Any] = Field(default_factory=dict, description="Step inputs")
    outputs: dict[str, Any] = Field(default_factory=dict, description="Step outputs")
    reasoning: str = Field(..., description="Human-readable step rationale")
    duration_ms: float = Field(default=0.0, ge=0.0, description="Step processing duration in milliseconds")


class DecisionTrace(BaseModel):
    """Full 10-stage decision trace chain."""

    model_config = ConfigDict(frozen=True)

    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    decision_id: str = Field(...)
    candidate_id: str | None = Field(default=None)
    symbol: str = Field(...)
    timeframe: str = Field(default="M15")
    direction: str = Field(default="Bullish")
    steps: list[TraceStep] = Field(default_factory=list)
    trace_complete: bool = Field(default=True)
    created_at: datetime = Field(default_factory=clock.now)


class EngineVersionInfo(BaseModel):
    """Engine and system version registry."""

    model_config = ConfigDict(frozen=True)

    market_data: str = Field(default="1.0.0")
    structure: str = Field(default="2.1.0")
    smart_money: str = Field(default="1.5.0")
    context: str = Field(default="1.2.0")
    evidence: str = Field(default="1.8.0")
    scenario: str = Field(default="2.0.0")
    decision: str = Field(default="1.9.0")
    strategy: str = Field(default="1.0.0")
    digital_twin: str = Field(default="1.0.0")
    risk_committee: str = Field(default="1.4.0")


class ConfigurationSnapshot(BaseModel):
    """Exact system and engine configuration snapshot at decision time."""

    model_config = ConfigDict(frozen=True)

    snapshot_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    configuration_version: str = Field(default="2026.07")
    risk_limits: dict[str, Any] = Field(default_factory=dict)
    evidence_weights: dict[str, Any] = Field(default_factory=dict)
    strategy_config: dict[str, Any] = Field(default_factory=dict)
    digital_twin_config: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=clock.now)


class TimelineEvent(BaseModel):
    """Chronological event entry in audit timeline."""

    model_config = ConfigDict(frozen=True)

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    engine: str = Field(...)
    event_type: str = Field(...)
    timestamp: datetime = Field(default_factory=clock.now)
    duration_ms: float = Field(default=0.0)
    version: str = Field(default="1.0.0")
    input_references: dict[str, Any] = Field(default_factory=dict)
    output_references: dict[str, Any] = Field(default_factory=dict)


class TradeStory(BaseModel):
    """Structured human-readable narrative story for a trade candidate decision."""

    model_config = ConfigDict(frozen=True)

    story_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    decision_id: str = Field(...)
    symbol: str = Field(...)
    market_summary: str = Field(...)
    structural_analysis: str = Field(...)
    institutional_activity: str = Field(...)
    context: str = Field(...)
    evidence_evaluation: str = Field(...)
    scenario_analysis: str = Field(...)
    decision_rationale: str = Field(...)
    strategy_selection: str = Field(...)
    digital_twin_stress_test: str = Field(...)
    risk_review: str = Field(...)
    final_outcome: str = Field(...)
    full_narrative: str = Field(...)
    created_at: datetime = Field(default_factory=clock.now)


class DecisionDiff(BaseModel):
    """Comparison report between two decisions."""

    model_config = ConfigDict(frozen=True)

    diff_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    decision_id_a: str = Field(...)
    decision_id_b: str = Field(...)
    symbol_a: str = Field(...)
    symbol_b: str = Field(...)
    evidence_differences: list[str] = Field(default_factory=list)
    scenario_differences: list[str] = Field(default_factory=list)
    policy_differences: list[str] = Field(default_factory=list)
    configuration_differences: list[str] = Field(default_factory=list)
    outcome_differences: list[str] = Field(default_factory=list)
    summary: str = Field(...)
    created_at: datetime = Field(default_factory=clock.now)


class AuditRecord(BaseModel):
    """Structured JSON Audit Object matching Phase 12 specification."""

    model_config = ConfigDict(frozen=True)

    audit_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique audit ID")
    decision_id: str = Field(..., description="Associated decision ID")
    trace_complete: bool = Field(default=True, description="Whether full 10-stage trace is complete")
    engine_versions: EngineVersionInfo = Field(default_factory=EngineVersionInfo, description="Engine versions dict")
    configuration_version: str = Field(default="2026.07", description="Configuration version string")
    decision_story: str = Field(..., description="Human-readable decision story narrative")
    timeline: list[TimelineEvent] = Field(default_factory=list, description="Chronological timeline events")
    reproducible: bool = Field(default=True, description="Whether decision is fully reproducible under config")
    trace: DecisionTrace | None = Field(default=None, description="Detailed 10-stage decision trace")
    configuration_snapshot: ConfigurationSnapshot | None = Field(
        default=None, description="Exact configuration snapshot"
    )
    created_at: datetime = Field(default_factory=clock.now, description="Audit record timestamp")


class AuditRecordListResponse(BaseModel):
    """API response contract for listing audit records."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    audits: list[AuditRecord] = Field(default_factory=list)


class AuditRecordResponse(BaseModel):
    """API response contract for single audit record."""

    model_config = ConfigDict(frozen=True)

    audit: AuditRecord


class TradeStoryResponse(BaseModel):
    """API response contract for trade story."""

    model_config = ConfigDict(frozen=True)

    story: TradeStory


class DecisionDiffResponse(BaseModel):
    """API response contract for decision diff."""

    model_config = ConfigDict(frozen=True)

    diff: DecisionDiff
