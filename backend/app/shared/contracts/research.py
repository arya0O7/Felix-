"""Shared Pydantic contracts for Phase 17 AI Research & Continuous Improvement Platform."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class ExperimentStatus(str, Enum):
    """Research experiment lifecycle status."""

    PROPOSED = "Proposed"
    SCHEDULED = "Scheduled"
    RUNNING = "Running"
    COMPLETED = "Completed"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    ARCHIVED = "Archived"


class PromotionStage(str, Enum):
    """Multi-stage human approval workflow stages."""

    RESEARCH = "Research"
    REPLAY_VALIDATION = "ReplayValidation"
    PAPER_TRADING = "PaperTrading"
    STAGING = "Staging"
    PRODUCTION = "Production"


class ResearchPerformanceMetrics(BaseModel):
    """Institutional research performance metrics."""

    model_config = ConfigDict(frozen=True)

    cagr_pct: float = Field(default=24.5)
    sharpe_ratio: float = Field(default=2.1)
    sortino_ratio: float = Field(default=3.2)
    calmar_ratio: float = Field(default=4.5)
    profit_factor: float = Field(default=1.85)
    win_rate_pct: float = Field(default=68.5)
    expectancy_r: float = Field(default=0.85)
    max_drawdown_pct: float = Field(default=4.2)
    recovery_factor: float = Field(default=5.8)


class ResearchExperiment(BaseModel):
    """Isolated research experiment contract."""

    model_config = ConfigDict(frozen=True)

    experiment_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(...)
    hypothesis: str = Field(...)
    category: str = Field(default="ParameterOptimization")  # Evidence, Strategy, Risk, Parameter, Portfolio
    status: ExperimentStatus | str = Field(default=ExperimentStatus.PROPOSED)
    parameters: dict[str, Any] = Field(default_factory=dict)
    results: ResearchPerformanceMetrics | None = Field(default=None)
    author: str = Field(default="quant_researcher_1")
    created_at: datetime = Field(default_factory=clock.now)
    completed_at: datetime | None = Field(default=None)


class BenchmarkComparison(BaseModel):
    """Statistical benchmark comparison contract (Strategy A vs B)."""

    model_config = ConfigDict(frozen=True)

    benchmark_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    experiment_id_a: str = Field(...)
    experiment_id_b: str = Field(...)
    sharpe_diff: float = Field(...)
    win_rate_diff_pct: float = Field(...)
    p_value: float = Field(default=0.02)
    statistically_significant: bool = Field(default=True)
    winner_experiment_id: str = Field(...)
    summary: str = Field(...)
    created_at: datetime = Field(default_factory=clock.now)


class AIObservation(BaseModel):
    """AI Research Assistant observation contract."""

    model_config = ConfigDict(frozen=True)

    observation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    experiment_id: str | None = Field(default=None)
    category: str = Field(default="RegimeSuitability")  # UnderperformingStrategy, RegimeSuitability, LatencyAnomaly, Recommendation
    insight: str = Field(...)
    recommendation: str = Field(...)
    confidence_score: float = Field(default=0.92, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=clock.now)


class KnowledgeArticle(BaseModel):
    """Knowledge Base article contract."""

    model_config = ConfigDict(frozen=True)

    article_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(...)
    category: str = Field(default="ResearchNote")
    content_markdown: str = Field(...)
    tags: list[str] = Field(default_factory=list)
    author: str = Field(default="QuantTeam")
    created_at: datetime = Field(default_factory=clock.now)


class PromotionRecord(BaseModel):
    """Human-in-the-loop promotion audit record contract."""

    model_config = ConfigDict(frozen=True)

    promotion_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    experiment_id: str = Field(...)
    current_stage: PromotionStage | str = Field(...)
    next_stage: PromotionStage | str = Field(...)
    approved_by: str = Field(...)
    comments: str = Field(...)
    promoted_at: datetime = Field(default_factory=clock.now)


class ResearchExperimentListResponse(BaseModel):
    """API response for experiments list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    experiments: list[ResearchExperiment] = Field(default_factory=list)


class KnowledgeListResponse(BaseModel):
    """API response for knowledge base search."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    articles: list[KnowledgeArticle] = Field(default_factory=list)
