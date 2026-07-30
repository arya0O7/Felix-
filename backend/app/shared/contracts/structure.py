"""Market Structure Shared Contracts.

Public Pydantic data models for market structure detection, classification,
BOS, CHoCH, and overall structure analysis response.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SwingPoint(BaseModel):
    """Represents a detected Swing High or Swing Low."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Unique identifier for the swing point")
    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)
    swing_type: Literal["HIGH", "LOW"] = Field(..., description="HIGH or LOW")
    level: Literal["MAJOR", "MINOR"] = Field(
        default="MAJOR", description="MAJOR or MINOR structure"
    )
    price: float = Field(..., description="Swing price level")
    timestamp: datetime = Field(..., description="Candle timestamp of swing point")
    index: int = Field(default=0, ge=0, description="Sequential candle index")


class MajorStructureFlags(BaseModel):
    """Boolean flags indicating presence of structural highs and lows."""

    model_config = ConfigDict(frozen=True)

    hh: bool = Field(default=False, description="Higher High detected")
    hl: bool = Field(default=False, description="Higher Low detected")
    lh: bool = Field(default=False, description="Lower High detected")
    ll: bool = Field(default=False, description="Lower Low detected")


class BOSResult(BaseModel):
    """Break of Structure (BOS) details."""

    model_config = ConfigDict(frozen=True)

    detected: bool = Field(default=False, description="True if BOS occurred")
    direction: Literal["Bullish", "Bearish"] | None = Field(
        default=None, description="BOS direction if detected"
    )
    price: float | None = Field(
        default=None, description="Breakout price level"
    )
    timestamp: datetime | None = Field(
        default=None, description="Timestamp of break"
    )
    broken_swing_id: str | None = Field(
        default=None, description="ID of broken swing point"
    )


class CHoCHResult(BaseModel):
    """Change of Character (CHoCH) structural reversal details."""

    model_config = ConfigDict(frozen=True)

    detected: bool = Field(default=False, description="True if CHoCH occurred")
    direction: Literal["Bullish", "Bearish"] | None = Field(
        default=None, description="New structural direction"
    )
    previous_trend: str | None = Field(
        default=None, description="Trend prior to reversal"
    )
    new_trend: str | None = Field(
        default=None, description="Trend after reversal"
    )
    confirmation_timestamp: datetime | None = Field(
        default=None, description="Timestamp of confirming candle"
    )
    broken_swing_id: str | None = Field(
        default=None, description="ID of broken structural swing"
    )


class StructureAnalysis(BaseModel):
    """Comprehensive Market Structure output contract matching Phase 2 specification."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., examples=["XAUUSD"])
    timeframe: str = Field(..., examples=["M15"])
    trend: Literal[
        "Strong Bullish",
        "Bullish",
        "Weak Bullish",
        "Neutral",
        "Weak Bearish",
        "Bearish",
        "Strong Bearish",
    ] = Field(..., description="7-stage structure trend classification")
    confidence: int = Field(
        ..., ge=0, le=100, description="Structure confidence score (0-100)"
    )
    major_structure: MajorStructureFlags
    bos: BOSResult
    choch: CHoCHResult
    latest_swing_high: float | None = Field(
        default=None, description="Price of latest major swing high"
    )
    latest_swing_low: float | None = Field(
        default=None, description="Price of latest major swing low"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Analysis computation timestamp"
    )


class MultiTimeframeStructure(BaseModel):
    """Structure snapshot across multiple timeframes for a single symbol."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframes: dict[str, StructureAnalysis]
    dominant_trend: str
    overall_confidence: int


# Alias for explicit contract naming compatibility
MarketStructureResponse = StructureAnalysis

