"""
OmniTrader Paper Trading Engine - simulated execution with P&L tracking.
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.exceptions import InsufficientFunds, OrderRejected
from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction
from omnitrader.schemas.models import (
    PaperOrder,
    PaperOrderStatus,
    PortfolioState,
    TradeDecision,
)

log = get_logger(__name__, component="paper_trader")


class PaperTrader:
    """Paper-only execution with P&L tracking and durable state."""

    def __init__(
        self,
        initial_capital: float = 0,
        storage_path: Optional[str | Path] = None,
    ):
        capital = initial_capital or config.initial_capital
        self.portfolio = PortfolioState(cash=capital, total_value=capital)
        self.orders: List[PaperOrder] = []
        self._client_orders: Dict[str, PaperOrder] = {}
        self._storage_path = (
            Path(storage_path)
            if storage_path is not None
            else config.storage_dir / "paper_trades.json"
        )
        self._load_state()

    def execute(
        self,
        decision: TradeDecision,
        current_price: float,
        client_order_id: Optional[str] = None,
    ) -> Optional[PaperOrder]:
        """Execute a paper trade, optionally deduplicated by client order ID."""
        client_order_id = client_order_id.strip() if client_order_id else None
        if client_order_id and client_order_id in self._client_orders:
            log.info("Returning existing paper order for client_order_id=%s", client_order_id)
            return self._client_orders[client_order_id]

        if decision.direction == Direction.HOLD:
            log.info("HOLD signal for %s - no action", decision.ticker)
            return None
        if not math.isfinite(current_price) or current_price <= 0:
            log.warning("Invalid execution price for %s: %r", decision.ticker, current_price)
            return None

        quantity = decision.quantity or self._calculate_quantity(
            decision.ticker, current_price, decision.direction
        )
        if quantity <= 0:
            log.warning("Calculated quantity is 0 for %s", decision.ticker)
            return None

        order = PaperOrder(
            client_order_id=client_order_id,
            ticker=decision.ticker,
            direction=decision.direction,
            quantity=quantity,
            price=current_price,
            order_type=decision.order_type,
            decision_id=decision.id,
            correlation_id=decision.correlation_id,
        )

        try:
            order.status = PaperOrderStatus.SUBMITTED
            if decision.direction == Direction.BUY:
                self._execute_buy(order)
            elif decision.direction == Direction.SELL:
                self._execute_sell(order)

            order.filled = True
            order.status = PaperOrderStatus.FILLED
            order.fill_price = current_price
            order.filled_at = datetime.utcnow()
            self.orders.append(order)
            if client_order_id:
                self._client_orders[client_order_id] = order

            self.portfolio.marks[order.ticker] = current_price
            self._update_portfolio_value(prices={order.ticker: current_price})
            self._save_state()

            log.info(
                "%s %s %s @ $%.2f",
                "BOUGHT" if decision.direction == Direction.BUY else "SOLD",
                quantity,
                decision.ticker,
                current_price,
                extra={
                    "ticker": decision.ticker,
                    "action": decision.direction.value,
                    "confidence": decision.confidence,
                },
            )
            return order

        except (InsufficientFunds, OrderRejected) as exc:
            order.status = PaperOrderStatus.REJECTED
            log.warning("Order rejected: %s", exc)
            return None

    def _execute_buy(self, order: PaperOrder) -> None:
        """Process a BUY order."""
        cost = order.quantity * order.price + config.commission_per_trade
        if cost > self.portfolio.cash:
            raise InsufficientFunds(
                f"Need ${cost:,.2f} but only have ${self.portfolio.cash:,.2f}"
            )

        self.portfolio.cash -= cost
        order.commission = config.commission_per_trade
        current_shares = self.portfolio.positions.get(order.ticker, 0)
        current_cost = self.portfolio.cost_basis.get(order.ticker, 0)
        new_shares = current_shares + order.quantity
        new_cost = (
            (current_cost * current_shares + order.price * order.quantity) / new_shares
            if new_shares > 0
            else 0
        )
        self.portfolio.positions[order.ticker] = new_shares
        self.portfolio.cost_basis[order.ticker] = new_cost
        self.portfolio.trade_count += 1

    def _execute_sell(self, order: PaperOrder) -> None:
        """Process a SELL order."""
        current_shares = self.portfolio.positions.get(order.ticker, 0)
        if current_shares <= 0:
            raise OrderRejected(f"No position in {order.ticker} to sell")

        sell_qty = min(order.quantity, current_shares)
        order.quantity = sell_qty
        proceeds = sell_qty * order.price - config.commission_per_trade
        cost_basis = self.portfolio.cost_basis.get(order.ticker, order.price)
        pnl = (order.price - cost_basis) * sell_qty
        order.pnl = pnl
        order.commission = config.commission_per_trade
        self.portfolio.cash += proceeds
        self.portfolio.realized_pnl += pnl

        remaining = current_shares - sell_qty
        if remaining <= 0:
            self.portfolio.positions.pop(order.ticker, None)
            self.portfolio.cost_basis.pop(order.ticker, None)
            self.portfolio.marks.pop(order.ticker, None)
        else:
            self.portfolio.positions[order.ticker] = remaining

        self.portfolio.trade_count += 1
        if pnl > 0:
            self.portfolio.win_count += 1
        else:
            self.portfolio.loss_count += 1

    def _calculate_quantity(self, ticker: str, price: float, direction: Direction) -> int:
        """Calculate position size based on config constraints."""
        if direction == Direction.BUY:
            max_allocation = self.portfolio.total_value * config.max_position_pct
            max_by_cash = self.portfolio.cash * 0.95
            available = min(max_allocation, max_by_cash)
            return int(available / price) if price > 0 else 0
        if direction == Direction.SELL:
            return self.portfolio.positions.get(ticker, 0)
        return 0

    def _update_portfolio_value(
        self,
        default_price: float = 0,
        prices: Optional[Dict[str, float]] = None,
    ) -> None:
        """Recalculate value with per-symbol marks and cost-basis fallbacks."""
        if prices:
            for ticker, price in prices.items():
                if math.isfinite(price) and price > 0:
                    self.portfolio.marks[ticker] = price

        position_value = 0.0
        unrealized_pnl = 0.0
        for ticker, shares in self.portfolio.positions.items():
            mark = self.portfolio.marks.get(ticker, self.portfolio.cost_basis.get(ticker, default_price))
            if mark is None or not math.isfinite(mark) or mark <= 0:
                continue
            position_value += shares * mark
            unrealized_pnl += (mark - self.portfolio.cost_basis.get(ticker, mark)) * shares

        self.portfolio.total_value = self.portfolio.cash + position_value
        self.portfolio.unrealized_pnl = unrealized_pnl
        self.portfolio.updated_at = datetime.utcnow()

    def get_trade_history(self) -> List[Dict]:
        """Return trade history as serializable dicts."""
        return [order.model_dump() for order in self.orders]

    def _save_state(self) -> None:
        """Persist state through a same-directory flush-and-replace."""
        temporary_path: Optional[Path] = None
        try:
            self._storage_path.parent.mkdir(parents=True, exist_ok=True)
            state = {
                "portfolio": self.portfolio.model_dump(mode="json"),
                "orders": [order.model_dump(mode="json") for order in self.orders[-100:]],
                "client_orders": {
                    client_id: order.model_dump(mode="json")
                    for client_id, order in self._client_orders.items()
                },
            }
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._storage_path.parent,
                prefix=f".{self._storage_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(state, temporary, indent=2, default=str)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, self._storage_path)
        except Exception as exc:
            log.error("Failed to save state: %s", exc)
            if temporary_path:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def _load_state(self) -> None:
        """Load persisted portfolio, orders, and idempotency keys."""
        try:
            if not self._storage_path.exists():
                return
            with self._storage_path.open(encoding="utf-8") as state_file:
                state = json.load(state_file)
            if "portfolio" in state:
                self.portfolio = PortfolioState.model_validate(state["portfolio"])

            loaded_orders = []
            for raw_order in state.get("orders", []):
                try:
                    loaded_orders.append(PaperOrder.model_validate(raw_order))
                except Exception as exc:
                    log.warning("Skipping invalid persisted paper order: %s", exc)
            self.orders = loaded_orders[-100:]
            self._client_orders = {
                order.client_order_id: order
                for order in self.orders
                if order.client_order_id
            }
            for client_id, raw_order in state.get("client_orders", {}).items():
                try:
                    self._client_orders[client_id] = PaperOrder.model_validate(raw_order)
                except Exception as exc:
                    log.warning("Skipping invalid persisted client order %s: %s", client_id, exc)

            self._update_portfolio_value()
            log.info(
                f"Loaded portfolio: ${self.portfolio.total_value:,.2f} ({self.portfolio.trade_count} trades)"
            )
        except Exception as exc:
            log.warning("Could not load saved state: %s", exc)
