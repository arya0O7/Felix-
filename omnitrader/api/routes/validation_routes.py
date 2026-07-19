"""
Market validation API routes.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from omnitrader.core.logging import get_logger
from omnitrader.schemas.models import MarketSnapshot, TradeDecision, DataMetadata
from omnitrader.validation.market_check import MarketValidator

log = get_logger(__name__, component="validation_routes")

router = APIRouter(prefix="/api/validation", tags=["validation"])


class ValidateRequest(BaseModel):
    ticker: str
    current_price: float
    prev_close: float = 0.0
    day_change_pct: float = 0.0
    volume: float = 0.0
    avg_volume_20d: float = 0.0
    high_52w: Optional[float] = None
    low_52w: Optional[float] = None
    direction: str = "BUY"
    confidence: float = 0.5
    bid: Optional[float] = None
    ask: Optional[float] = None
    data_age_seconds: Optional[float] = None
    provider: str = "unknown"
    quality_score: float = 1.0


@router.post("/check")
def validate_market_data(request: ValidateRequest) -> Dict[str, Any]:
    """Validate market data quality before trade execution."""
    try:
        snapshot = MarketSnapshot(
            ticker=request.ticker,
            current_price=request.current_price,
            prev_close=request.prev_close,
            day_change_pct=request.day_change_pct,
            volume=request.volume,
            avg_volume_20d=request.avg_volume_20d,
            high_52w=request.high_52w,
            low_52w=request.low_52w,
        )

        decision = TradeDecision(
            ticker=request.ticker,
            direction=request.direction,
            confidence=request.confidence,
        )

        metadata = DataMetadata(
            provider=request.provider,
            quality_score=request.quality_score,
        )

        validator = MarketValidator()
        result = validator.validate(snapshot, decision, metadata, bid=request.bid, ask=request.ask)

        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
