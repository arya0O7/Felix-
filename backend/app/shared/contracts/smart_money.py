"""Smart Money Data Contracts.

Pydantic schemas for Order Blocks, Fair Value Gaps, Supply & Demand Zones,
Imbalances, Premium/Discount Zones, Breaker Blocks, and Market Efficiency.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OrderBlock(BaseModel):
    """Bullish or Bearish Order Block."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    type: Literal["Bullish", "Bearish"]
    price_top: float
    price_bottom: float
    creation_timestamp: datetime
    freshness: Literal["Fresh", "Tested", "Mitigated", "Invalidated"] = "Fresh"
    touch_count: int = Field(default=0, ge=0)
    score: int = Field(default=85, ge=0, le=100)


class FairValueGap(BaseModel):
    """Bullish or Bearish Fair Value Gap (FVG)."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    type: Literal["Bullish", "Bearish"]
    top_price: float
    bottom_price: float
    gap_size: float
    creation_timestamp: datetime
    status: Literal["Open", "Partially Filled", "Fully Filled"] = "Open"
    fill_percentage: float = Field(default=0.0, ge=0.0, le=100.0)


class SupplyDemandZone(BaseModel):
    """Institutional Supply or Demand Zone."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    zone_type: Literal["Supply", "Demand"]
    top_price: float
    bottom_price: float
    creation_timestamp: datetime
    freshness: Literal["Fresh", "Retested", "Exhausted"] = "Fresh"
    retest_count: int = Field(default=0, ge=0)
    strength_score: int = Field(default=80, ge=0, le=100)


class Imbalance(BaseModel):
    """Volume or Price Imbalance."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    type: Literal["Volume Imbalance", "Price Imbalance"]
    price_level: float
    timestamp: datetime
    delivery_state: Literal["Efficient", "Inefficient"] = "Inefficient"


class PremiumDiscountZone(BaseModel):
    """Premium / Discount Analysis for Dealing Range."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    range_high: float
    range_low: float
    equilibrium: float
    zone: Literal["Premium", "Equilibrium", "Discount"]
    percentage: float = Field(..., ge=0.0, le=100.0)


class BreakerBlock(BaseModel):
    """Bullish or Bearish Breaker Block."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    type: Literal["Bullish", "Bearish"]
    top_price: float
    bottom_price: float
    timestamp: datetime
    mitigated: bool = False


class MarketEfficiency(BaseModel):
    """Market Efficiency and Regime Metrics."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    score: int = Field(..., ge=0, le=100)
    state: Literal[
        "Clean Trend",
        "Choppy Market",
        "Compression",
        "Expansion",
        "Volatility Regime",
    ]


class SmartMoneyResponse(BaseModel):
    """Complete Smart Money Engine output JSON matching Phase 3 specifications."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., examples=["XAUUSD"])
    timeframe: str = Field(..., examples=["M15"])
    liquidity: dict = Field(
        ...,
        examples=[
            {
                "buy_side": [],
                "sell_side": [],
                "latest_sweep": None,
            }
        ],
    )
    order_blocks: list[OrderBlock] = Field(default_factory=list)
    fair_value_gaps: list[FairValueGap] = Field(default_factory=list)
    supply_demand: list[SupplyDemandZone] = Field(default_factory=list)
    premium_discount: PremiumDiscountZone
    market_efficiency: MarketEfficiency
    timestamp: datetime = Field(default_factory=datetime.utcnow)
