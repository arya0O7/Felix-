"""Multi-Asset Position & Cash Accounting with Decimal Precision."""

from decimal import Decimal
from typing import NamedTuple

from app.backtest_engine.events import FillEvent


class PositionRecord(NamedTuple):
    symbol: str
    quantity: Decimal
    average_entry_price: Decimal


class PortfolioTracker:
    """Tracks multi-asset position balances and cash with Decimal precision."""

    def __init__(self, initial_cash: Decimal = Decimal("100000.00")) -> None:
        self._initial_cash: Decimal = initial_cash
        self._cash: Decimal = initial_cash
        self._positions: dict[str, Decimal] = {}
        self._entry_prices: dict[str, Decimal] = {}

    @property
    def cash(self) -> Decimal:
        return self._cash

    def get_position(self, symbol: str) -> Decimal:
        return self._positions.get(symbol, Decimal("0.0"))

    def process_fill(self, fill: FillEvent) -> None:
        """Update cash balance and positions from FillEvent."""
        qty = Decimal(str(fill.quantity))
        price = Decimal(str(fill.fill_price))
        comm = Decimal(str(fill.commission))

        curr_qty = self.get_position(fill.symbol)

        if fill.side == "BUY":
            cost = (qty * price) + comm
            self._cash -= cost
            new_qty = curr_qty + qty

            if curr_qty >= 0:
                total_value = (curr_qty * self._entry_prices.get(fill.symbol, price)) + (qty * price)
                self._entry_prices[fill.symbol] = total_value / new_qty if new_qty > 0 else price
            self._positions[fill.symbol] = new_qty

        elif fill.side == "SELL":
            proceeds = (qty * price) - comm
            self._cash += proceeds
            new_qty = curr_qty - qty

            if new_qty == Decimal("0"):
                self._entry_prices.pop(fill.symbol, None)
            self._positions[fill.symbol] = new_qty

    def total_equity(self, current_prices: dict[str, float]) -> Decimal:
        """Calculate total portfolio equity (cash + position values)."""
        position_value = Decimal("0.0")
        for sym, qty in self._positions.items():
            if qty != Decimal("0.0") and sym in current_prices:
                price = Decimal(str(current_prices[sym]))
                position_value += qty * price
        return self._cash + position_value
