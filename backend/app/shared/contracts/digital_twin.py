"""Shared Pydantic contracts for Phase 11 Digital Twin Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class SimulationMode(str, Enum):
    """Stress testing simulation modes."""

    HISTORICAL_REPLAY = "HistoricalReplay"
    MONTE_CARLO = "MonteCarlo"
    SLIPPAGE = "SlippageSimulation"
    LATENCY = "LatencySimulation"
    GAP = "GapSimulation"
    VOLATILITY_STRESS = "VolatilityStress"


class DigitalTwinApproval(str, Enum):
    """Recommendation produced by Digital Twin stress testing."""

    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


class DigitalTwinRunConfig(BaseModel):
    """Configurable stress simulation parameters."""

    model_config = ConfigDict(frozen=True)

    simulations: int = Field(default=100, ge=1, le=1000, description="Total simulation iterations to run")
    modes: list[SimulationMode | str] = Field(
        default_factory=lambda: [
            SimulationMode.HISTORICAL_REPLAY,
            SimulationMode.MONTE_CARLO,
            SimulationMode.SLIPPAGE,
            SimulationMode.LATENCY,
            SimulationMode.GAP,
            SimulationMode.VOLATILITY_STRESS,
        ],
        description="Stress testing modes to execute",
    )
    base_slippage_pips: float = Field(default=1.0, ge=0.0)
    base_latency_ms: float = Field(default=150.0, ge=0.0)
    volatility_multiplier: float = Field(default=1.5, ge=0.1)


class TwinMetrics(BaseModel):
    """Calculated statistical metrics across simulation batch."""

    model_config = ConfigDict(frozen=True)

    expected_return: float = Field(..., description="Expected return % or R multiplier")
    expected_drawdown: float = Field(..., description="Expected drawdown %")
    worst_drawdown: float = Field(..., description="Worst-case drawdown %")
    expected_win_rate: float = Field(..., ge=0.0, le=100.0, description="Expected win rate %")
    profit_factor: float = Field(..., ge=0.0, description="Profit factor ratio")
    maximum_drawdown: float = Field(..., description="Maximum drawdown %")
    average_drawdown: float = Field(..., description="Average drawdown %")
    expected_reward_risk: float = Field(..., description="Expected reward:risk ratio")
    avg_holding_time_hours: float = Field(..., description="Average holding time in hours")
    max_adverse_excursion_pips: float = Field(..., description="Maximum Adverse Excursion (MAE) pips")
    max_favorable_excursion_pips: float = Field(..., description="Maximum Favorable Excursion (MFE) pips")
    robustness_score: float = Field(..., ge=0.0, le=100.0, description="Overall strategy robustness score %")


class FailureAnalysis(BaseModel):
    """Automated vulnerability diagnosis and failure flags."""

    model_config = ConfigDict(frozen=True)

    frequent_stop_outs: bool = Field(default=False)
    excessive_slippage_sensitivity: bool = Field(default=False)
    poor_robustness: bool = Field(default=False)
    high_dependency_on_perfect_fills: bool = Field(default=False)
    excessive_latency_sensitivity: bool = Field(default=False)
    warnings: list[str] = Field(default_factory=list)


class TwinReport(BaseModel):
    """Structured JSON Twin Report matching Phase 11 specification."""

    model_config = ConfigDict(frozen=True)

    report_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Unique report ID"
    )
    strategy_id: str = Field(..., description="Evaluated strategy ID")
    simulations: int = Field(..., ge=1, description="Number of simulation iterations run")
    expected_return: float = Field(..., description="Expected return %")
    expected_drawdown: float = Field(..., description="Expected drawdown %")
    worst_drawdown: float = Field(..., description="Worst-case drawdown %")
    expected_win_rate: float = Field(..., ge=0.0, le=100.0, description="Expected win rate %")
    profit_factor: float = Field(..., ge=0.0, description="Profit factor ratio")
    robustness: float = Field(..., ge=0.0, le=100.0, description="Robustness score % (0-100)")
    approval_recommendation: DigitalTwinApproval | str = Field(
        ..., description="Approval recommendation (PASS, WARN, FAIL)"
    )
    warnings: list[str] = Field(default_factory=list, description="Warning messages and sensitivity notices")
    metrics: TwinMetrics | None = Field(default=None, description="Detailed statistical metrics breakdown")
    failure_analysis: FailureAnalysis | None = Field(default=None, description="Failure diagnosis breakdown")
    created_at: datetime = Field(default_factory=clock.now, description="Report creation timestamp")


class TwinReportListResponse(BaseModel):
    """API response contract for listing twin reports."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    reports: list[TwinReport] = Field(default_factory=list)


class TwinReportResponse(BaseModel):
    """API response contract for single twin report."""

    model_config = ConfigDict(frozen=True)

    report: TwinReport
