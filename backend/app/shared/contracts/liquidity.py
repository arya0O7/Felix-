"""Liquidity Data Contracts.

Pydantic schemas for Liquidity Levels, Pools, Sweeps, and Stop Hunts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LiquidityLevel(BaseModel):
    """Represents a specific liquidity price level (EQH, EQL, BSL, SSL)."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Unique liquidity level ID")
    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)
    type: Literal["EQH", "EQL", "BSL", "SSL"] = Field(
        ..., description="Liquidity type: Equal Highs, Equal Lows, Buy-Side, Sell-Side"
    )
    price: float = Field(..., description="Liquidity price level")
    touch_count: int = Field(default=1, ge=1, description="Number of touches")
    timestamp: datetime = Field(..., description="Creation/Detection timestamp")
    active: bool = Field(default=True, description="True if un-swept")


class LiquidityPool(BaseModel):
    """Concentration of liquidity across price levels."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    pool_type: Literal["BUY_SIDE", "SELL_SIDE"]
    price_min: float
    price_max: float
    levels: list[LiquidityLevel]
    total_volume_estimate: float = Field(default=0.0, ge=0)


class LiquiditySweep(BaseModel):
    """Liquidity sweep / stop hunt event details."""

    model_config = ConfigDict(frozen=True)

    id: str
    symbol: str
    timeframe: str
    direction: Literal["Buy-side Sweep", "Sell-side Sweep"]
    price: float = Field(..., description="Penetration price")
    swept_level_id: str | None = Field(default=None)
    timestamp: datetime
    confidence: int = Field(default=90, ge=0, le=100)
    status: Literal["Active", "Confirmed", "Invalidated"] = Field(default="Confirmed")
