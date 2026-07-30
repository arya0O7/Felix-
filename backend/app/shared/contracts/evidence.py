"""Evidence Shared Contracts.

Pydantic schemas for Evidence objects, category weights, composite snapshots,
and response contracts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EvidenceCategory = Literal[
    "MarketStructure",
    "SmartMoney",
    "MarketContext",
    "Indicators",
    "Participation",
]

EvidenceDirection = Literal["Bullish", "Bearish", "Neutral"]


class EvidenceItem(BaseModel):
    """Normalized evidence item contract matching Phase 5 specifications."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Unique evidence ID (UUID or hash)")
    category: EvidenceCategory = Field(..., description="Evidence category")
    name: str = Field(..., description="Descriptive evidence name")
    direction: EvidenceDirection = Field(..., description="Directional bias")
    strength: int = Field(..., ge=0, le=100, description="Evidence strength (0-100)")
    confidence: int = Field(
        ..., ge=0, le=100, description="Evidence confidence (0-100)"
    )
    weight: float = Field(..., ge=0.0, le=1.0, description="Normalized item weight")
    reason: str = Field(..., description="Explainable reason for evidence")
    timestamp: datetime = Field(..., description="Timestamp of creation")
    timeframe: str = Field(..., description="Associated timeframe")
    active: bool = Field(default=True, description="Active status indicator")


class EvidenceCategoryWeights(BaseModel):
    """Configurable evidence category weights."""

    model_config = ConfigDict(frozen=True)

    market_structure: float = Field(default=0.25, ge=0.0, le=1.0)
    smart_money: float = Field(default=0.30, ge=0.0, le=1.0)
    market_context: float = Field(default=0.20, ge=0.0, le=1.0)
    indicators: float = Field(default=0.15, ge=0.0, le=1.0)
    participation: float = Field(default=0.10, ge=0.0, le=1.0)


class CompositeEvidenceSnapshot(BaseModel):
    """Composite evidence score snapshot."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., examples=["XAUUSD"])
    timeframe: str = Field(..., examples=["M15"])
    bullish_score: int = Field(..., ge=0, le=100)
    bearish_score: int = Field(..., ge=0, le=100)
    neutral_score: int = Field(..., ge=0, le=100)
    active_evidence: int = Field(..., ge=0)
    top_evidence: list[EvidenceItem] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class EvidenceResponse(BaseModel):
    """Complete Evidence Engine output API response."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., examples=["XAUUSD"])
    timeframe: str = Field(..., examples=["M15"])
    composite: CompositeEvidenceSnapshot
    active_evidence: list[EvidenceItem] = Field(default_factory=list)
    weights: EvidenceCategoryWeights = Field(default_factory=EvidenceCategoryWeights)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
