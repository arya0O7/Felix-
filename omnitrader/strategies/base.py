"""Contracts shared by strategy implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Protocol, Tuple

import pandas as pd

from omnitrader.core.types import Direction
from omnitrader.schemas.models import TradeSignal


class Strategy(Protocol):
    """Structural protocol for a strategy consuming a signal frame."""

    @property
    def name(self) -> str: ...

    def generate(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal: ...


StrategyProtocol = Strategy


class BaseStrategy(ABC):
    """Small strategy base with common validation and signal construction."""

    required_signals: Tuple[str, ...] = ()

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable strategy identifier used in signal provenance."""

    def generate(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        """Evaluate only the final available bar in a signal frame."""
        self._validate_input(signals, ticker)
        return self._generate_latest(signals, ticker, timestamp=timestamp)

    def evaluate(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        """Readable alias for callers treating strategies as evaluators."""
        return self.generate(signals, ticker, timestamp=timestamp)

    def __call__(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        return self.generate(signals, ticker, timestamp=timestamp)

    def _validate_input(self, signals: pd.DataFrame, ticker: str) -> None:
        if not isinstance(signals, pd.DataFrame):
            raise TypeError("signals must be a pandas DataFrame")
        if signals.empty:
            raise ValueError("signals must contain at least one row")
        if not signals.index.is_monotonic_increasing:
            raise ValueError("signals must be ordered chronologically")
        if not ticker or not ticker.strip():
            raise ValueError("ticker must not be empty")
        missing = [name for name in self.required_signals if name not in signals.columns]
        if missing:
            raise ValueError(
                f"Strategy '{self.name}' requires signal columns: {', '.join(missing)}"
            )

    @abstractmethod
    def _generate_latest(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        """Build a strategy output from the final row."""

    @staticmethod
    def _latest_values(signals: pd.DataFrame) -> Dict[str, Any]:
        """Collect finite, scalar values from the final row for explainability."""
        row = signals.iloc[-1]
        values: Dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (bool, str, int, float)) and not pd.isna(value):
                values[str(key)] = value
        return values

    def _hold(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        reason: str,
        timestamp: datetime | None = None,
        indicators: Dict[str, Any] | None = None,
    ) -> TradeSignal:
        return TradeSignal(
            ticker=ticker,
            direction=Direction.HOLD,
            confidence=0.0,
            source=self.name,
            reasoning=reason,
            indicators=indicators or self._latest_values(signals),
            timestamp=timestamp or self._bar_timestamp(signals),
        )

    def _trade(
        self,
        signals: pd.DataFrame,
        ticker: str,
        direction: Direction,
        confidence: float,
        *,
        reason: str,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        row = signals.iloc[-1]
        close = row.get("close")
        entry_price = float(close) if close is not None and pd.notna(close) else None
        atr_value = row.get("atr_14")
        atr = float(atr_value) if atr_value is not None and pd.notna(atr_value) else None

        stop_loss = take_profit = None
        if entry_price is not None and atr is not None and atr > 0:
            if direction == Direction.BUY:
                stop_loss, take_profit = entry_price - 2 * atr, entry_price + 3 * atr
            else:
                stop_loss, take_profit = entry_price + 2 * atr, entry_price - 3 * atr

        return TradeSignal(
            ticker=ticker,
            direction=direction,
            confidence=max(0.0, min(1.0, confidence)),
            source=self.name,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            reasoning=reason,
            indicators=self._latest_values(signals),
            timestamp=timestamp or self._bar_timestamp(signals),
        )

    @staticmethod
    def _bar_timestamp(signals: pd.DataFrame) -> datetime:
        """Use the latest bar timestamp when the caller does not provide one."""
        value = signals.index[-1]
        if hasattr(value, "to_pydatetime"):
            return value.to_pydatetime()
        if isinstance(value, datetime):
            return value
        return datetime.utcnow()
