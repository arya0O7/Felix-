"""Position Manager for Phase 13 Paper Trading Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.paper import OrderStatus, PaperOrder, PaperPosition, PositionSide

logger = logging.getLogger(__name__)


class PositionManager:
    """Manages open and closed paper trading positions and calculates live P/L."""

    def __init__(self) -> None:
        self.open_positions: dict[str, PaperPosition] = {}
        self.closed_positions: list[PaperPosition] = []

    def open_position_from_order(self, order: PaperOrder) -> PaperPosition:
        """Create an open position from a filled order."""
        entry_price = order.filled_price or order.requested_price
        side_str = order.side.value if hasattr(order.side, "value") else str(order.side)

        margin_used = (entry_price * order.quantity_lots * 100000.0) / 100.0  # 1:100 leverage

        pos = PaperPosition(
            order_id=order.order_id,
            strategy_id=order.strategy_id,
            decision_id=order.decision_id,
            symbol=order.symbol,
            side=side_str,
            entry_price=entry_price,
            current_price=entry_price,
            quantity_lots=order.quantity_lots,
            stop_loss=order.stop_loss,
            take_profit=order.take_profit,
            margin_used_usd=round(margin_used, 2),
            is_open=True,
            opened_at=clock.now(),
        )

        self.open_positions[pos.position_id] = pos
        logger.info("Opened PaperPosition %s for %s (%s @ %.5f)", pos.position_id, pos.symbol, pos.side, entry_price)
        return pos

    def update_positions_on_tick(
        self, symbol: str, current_bid: float, current_ask: float
    ) -> list[PaperPosition]:
        """Update live unrealized P/L and check stop loss / take profit triggers."""
        closed_in_tick: list[PaperPosition] = []

        for pos_id, pos in list(self.open_positions.items()):
            if pos.symbol != symbol:
                continue

            side_str = pos.side.value if hasattr(pos.side, "value") else str(pos.side)
            current_price = current_bid if side_str == PositionSide.LONG.value else current_ask

            # Calculate unrealized P/L in USD (1 lot = 100k units)
            pips_diff = (current_price - pos.entry_price) if side_str == PositionSide.LONG.value else (pos.entry_price - current_price)
            unrealized_pnl = pips_diff * pos.quantity_lots * 100000.0

            close_reason = None
            exit_price = current_price

            if pos.stop_loss:
                if side_str == PositionSide.LONG.value and current_bid <= pos.stop_loss:
                    close_reason = "Stop Loss"
                    exit_price = pos.stop_loss
                elif side_str == PositionSide.SHORT.value and current_ask >= pos.stop_loss:
                    close_reason = "Stop Loss"
                    exit_price = pos.stop_loss

            if not close_reason and pos.take_profit:
                if side_str == PositionSide.LONG.value and current_bid >= pos.take_profit:
                    close_reason = "Take Profit"
                    exit_price = pos.take_profit
                elif side_str == PositionSide.SHORT.value and current_ask <= pos.take_profit:
                    close_reason = "Take Profit"
                    exit_price = pos.take_profit

            if close_reason:
                closed_pos = self.close_position(position_id=pos_id, exit_price=exit_price)
                closed_in_tick.append(closed_pos)
            else:
                # Update current position state
                data = pos.model_dump()
                data["current_price"] = round(current_price, 5)
                data["unrealized_pnl_usd"] = round(unrealized_pnl, 2)
                self.open_positions[pos_id] = PaperPosition(**data)

        return closed_in_tick

    def close_position(self, position_id: str, exit_price: float) -> PaperPosition:
        """Close an open position and realize P/L."""
        pos = self.open_positions.pop(position_id)
        side_str = pos.side.value if hasattr(pos.side, "value") else str(pos.side)

        pips_diff = (exit_price - pos.entry_price) if side_str == PositionSide.LONG.value else (pos.entry_price - exit_price)
        realized_pnl = pips_diff * pos.quantity_lots * 100000.0

        data = pos.model_dump()
        data["exit_price"] = round(exit_price, 5)
        data["current_price"] = round(exit_price, 5)
        data["unrealized_pnl_usd"] = 0.0
        data["realized_pnl_usd"] = round(realized_pnl, 2)
        data["margin_used_usd"] = 0.0
        data["is_open"] = False
        data["closed_at"] = clock.now()

        closed_pos = PaperPosition(**data)
        self.closed_positions.append(closed_pos)
        logger.info("Closed PaperPosition %s (Realized P/L: $%.2f)", position_id, realized_pnl)

        return closed_pos
