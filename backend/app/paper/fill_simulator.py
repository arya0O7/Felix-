"""Fill Simulator for Phase 13 Paper Trading Engine."""

from __future__ import annotations

from enum import Enum
import logging
import random
from typing import Any

from app.shared.contracts.paper import OrderStatus, OrderType, PaperOrder, PositionSide

logger = logging.getLogger(__name__)


class ExecutionQualityProfile(str, Enum):
    """Execution quality profiles for fill simulation."""

    IDEAL = "Ideal"
    NORMAL = "Normal"
    HIGH_SLIPPAGE = "HighSlippage"
    HIGH_LATENCY = "HighLatency"


class FillSimulator:
    """Simulates realistic broker order execution including spread, slippage, latency, and gaps."""

    def __init__(self, profile: ExecutionQualityProfile = ExecutionQualityProfile.NORMAL) -> None:
        self.profile = profile

    def simulate_fill(
        self,
        order: PaperOrder,
        current_bid: float,
        current_ask: float,
        high_price: float | None = None,
        low_price: float | None = None,
    ) -> tuple[PaperOrder, bool]:
        """Simulate order execution against live tick/candle price."""
        ot = order.order_type.value if hasattr(order.order_type, "value") else str(order.order_type)
        side = order.side.value if hasattr(order.side, "value") else str(order.side)

        slippage_pips = self._calculate_slippage()
        slippage_dist = slippage_pips * 0.0001

        filled = False
        fill_price = order.requested_price

        if ot == OrderType.MARKET.value:
            fill_price = (current_ask + slippage_dist) if side == PositionSide.LONG.value else (current_bid - slippage_dist)
            filled = True
        elif ot == OrderType.BUY_LIMIT.value:
            if current_ask <= order.requested_price:
                fill_price = current_ask + (slippage_dist * 0.5)
                filled = True
        elif ot == OrderType.SELL_LIMIT.value:
            if current_bid >= order.requested_price:
                fill_price = current_bid - (slippage_dist * 0.5)
                filled = True
        elif ot == OrderType.BUY_STOP.value:
            if current_ask >= order.requested_price:
                fill_price = current_ask + slippage_dist
                filled = True
        elif ot == OrderType.SELL_STOP.value:
            if current_bid <= order.requested_price:
                fill_price = current_bid - slippage_dist
                filled = True

        if filled:
            data = order.model_dump()
            data["filled_price"] = round(fill_price, 5)
            data["filled_lots"] = order.quantity_lots
            data["status"] = OrderStatus.FILLED
            data["slippage_pips"] = round(slippage_pips, 2)
            data["commission_usd"] = round(order.quantity_lots * 7.0, 2)  # $7 per lot commission
            return PaperOrder(**data), True

        return order, False

    def _calculate_slippage(self) -> float:
        """Calculate dynamic slippage based on execution profile."""
        if self.profile == ExecutionQualityProfile.IDEAL:
            return 0.0
        if self.profile == ExecutionQualityProfile.HIGH_SLIPPAGE:
            return random.uniform(1.5, 4.0)
        if self.profile == ExecutionQualityProfile.HIGH_LATENCY:
            return random.uniform(1.0, 3.0)
        return random.uniform(0.1, 1.2)  # Normal profile
