"""Bar t -> t+1 Order Execution Simulator with Partial Fills and Latency Processing."""

from datetime import datetime
from uuid import uuid4
from app.shared.contracts.candle import Candle
from app.backtest_engine.events import OrderEvent, FillEvent
from app.backtest_engine.execution.costs import CostModel


class ExecutionSimulator:
    """Simulates realistic order execution over historical market candles."""

    def __init__(
        self,
        cost_model: CostModel | None = None,
        max_bar_volume_pct: float = 0.1,  # Max 10% of bar volume per fill
    ) -> None:
        self.cost_model = cost_model or CostModel()
        self.max_bar_volume_pct = max_bar_volume_pct

    def process_order(self, order: OrderEvent, fill_candle: Candle) -> FillEvent | None:
        """Process order submitted on bar t using fill_candle (bar t+1).

        Enforces:
          1. Bar t -> t+1 execution rule (fill_candle.timestamp > order.timestamp).
          2. Partial fill volume limits (min(order.quantity, max_bar_volume_pct * bar.volume)).
          3. Slippage & Cost calculation via CostModel.
        """
        if fill_candle.timestamp <= order.timestamp:
            raise ValueError(f"Execution Error: Fill candle timestamp {fill_candle.timestamp} <= Order timestamp {order.timestamp}")

        nominal_price = fill_candle.open
        bar_volume = float(fill_candle.volume) if fill_candle.volume > 0 else 1000.0

        # Partial fill capacity limit
        max_fillable_qty = max(1.0, bar_volume * self.max_bar_volume_pct)
        fill_quantity = min(order.quantity, max_fillable_qty)

        fill_price, commission, slippage = self.cost_model.calculate_costs(
            side=order.side,
            price=nominal_price,
            quantity=fill_quantity,
            bar_volume=bar_volume,
        )

        return FillEvent(
            fill_id=f"fill_{uuid4().hex[:8]}",
            order_id=order.order_id,
            timestamp=fill_candle.timestamp,
            symbol=order.symbol,
            side=order.side,
            quantity=fill_quantity,
            fill_price=fill_price,
            commission=commission,
            slippage=slippage,
        )
