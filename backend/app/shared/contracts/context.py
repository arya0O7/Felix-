"""Market Context Shared Contracts.

Pydantic schemas for Market Regime, Trading Session, Volatility Metrics,
Trend Quality, Market Efficiency, Participation, and Context Summary.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RegimeType = Literal[
    "Strong Trend",
    "Weak Trend",
    "Range",
    "Compression",
    "Expansion",
    "Breakout",
    "Pullback",
    "Reversal",
    "News Driven",
    "High Volatility",
    "Low Volatility",
]

SessionType = Literal[
    "Asian Session",
    "London Session",
    "New York Session",
    "London/New York Overlap",
    "Market Open/Close",
]


class RegimeClassification(BaseModel):
    """Market Regime classification with confidence score and evidence."""

    model_config = ConfigDict(frozen=True)

    regime: RegimeType = Field(..., description="Current classified market regime")
    confidence: int = Field(
        ..., ge=0, le=100, description="Regime confidence score (0-100)"
    )
    evidence: list[str] = Field(
        default_factory=list, description="Supporting analytical evidence"
    )


class SessionAnalysis(BaseModel):
    """Trading Session details and liquidity expectations."""

    model_config = ConfigDict(frozen=True)

    session: SessionType
    utc_time: str
    expected_liquidity: Literal["Low", "Moderate", "High", "Peak"]
    is_overlap: bool = False
    is_market_open: bool = True


class VolatilityMetrics(BaseModel):
    """Volatility measurements and regime classification."""

    model_config = ConfigDict(frozen=True)

    score: int = Field(
        ..., ge=0, le=100, description="Normalized volatility score (0-100)"
    )
    regime: Literal["Low", "Normal", "High", "Extreme"]
    atr_percentile: float = Field(..., ge=0.0, le=100.0)
    is_expanding: bool = False
    abnormal_volatility: bool = False


class TrendQuality(BaseModel):
    """Trend quality assessment."""

    model_config = ConfigDict(frozen=True)

    score: int = Field(..., ge=0, le=100)
    cleanliness: Literal["Pristine", "Good", "Moderate", "Degraded"]
    momentum_persistence: float = Field(..., ge=0.0, le=100.0)
    explanation: str


class ContextEfficiency(BaseModel):
    """Context-level market price delivery efficiency."""

    model_config = ConfigDict(frozen=True)

    state: Literal["Efficient", "Inefficient", "Choppy", "Directional"]
    wick_body_ratio: float = Field(..., ge=0.0)
    gap_frequency: float = Field(..., ge=0.0)
    delivery_score: int = Field(..., ge=0, le=100)


class ParticipationMetrics(BaseModel):
    """Market participation estimates."""

    model_config = ConfigDict(frozen=True)

    score: int = Field(..., ge=0, le=100)
    relative_volume: float = Field(..., ge=0.0)
    classification: Literal["Institutional Heavy", "Moderate", "Retail Low"]


class MarketContextSummary(BaseModel):
    """Nested summary matching Phase 4 specifications."""

    model_config = ConfigDict(frozen=True)

    regime: str
    confidence: int
    session: str
    volatility: str
    trend_quality: int
    efficiency: int
    participation: int
    overall_score: int


class MarketContextResponse(BaseModel):
    """Complete Market Context output response."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., examples=["XAUUSD"])
    timeframe: str = Field(..., examples=["M15"])
    market_context: MarketContextSummary
    regime_detail: RegimeClassification
    session_detail: SessionAnalysis
    volatility_detail: VolatilityMetrics
    trend_quality_detail: TrendQuality
    efficiency_detail: ContextEfficiency
    participation_detail: ParticipationMetrics
    timestamp: datetime = Field(default_factory=datetime.utcnow)
