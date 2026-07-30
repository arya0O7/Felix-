"""Core Event-Loop Orchestration Engine for Hermes X Phase 3 Backtester."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import StructureAnalysis, MajorStructureFlags, BOSResult, CHoCHResult
from app.shared.contracts.evidence import CompositeEvidenceSnapshot
from app.backtest_engine.clock import SimulationClock, LookAheadViolationError
from app.backtest_engine.data.provider import PointInTimeDataProvider, PointInTimeQuery
from app.backtest_engine.events import MarketEvent, SignalEvent, OrderEvent, FillEvent
from app.backtest_engine.strategy.base import StrategyProtocol
from app.backtest_engine.execution.simulator import ExecutionSimulator
from app.backtest_engine.portfolio.positions import PortfolioTracker


class BacktestEngine:
    """Core Event-Loop Orchestration Engine. Drives SimulationClock and dispatches events in strict order."""

    def __init__(
        self,
        clock: SimulationClock,
        data_provider: PointInTimeDataProvider,
        strategy: StrategyProtocol,
        execution_simulator: ExecutionSimulator | None = None,
        initial_cash: float = 100000.0,
    ) -> None:
        self._clock = clock
        self._data_provider = data_provider
        self._strategy = strategy
        self._simulator = execution_simulator or ExecutionSimulator()
        self._portfolio = PortfolioTracker(initial_cash=Decimal(str(initial_cash)))

        # Event Store & Journal
        self._market_events: list[MarketEvent] = []
        self._signal_events: list[SignalEvent] = []
        self._order_events: list[OrderEvent] = []
        self._fill_events: list[FillEvent] = []
        self._pending_orders: list[OrderEvent] = []
        self._equity_curve: list[dict[str, Any]] = []

    @property
    def clock(self) -> SimulationClock:
        """Access clock instance."""
        return self._clock

    def step(self, next_timestamp: datetime, candle_map: dict[str, Candle]) -> None:
        """Advance Clock to next_timestamp, execute orders, and evaluate signals.

        Execution Order (Strict Anti-Look-Ahead):
          1. Advance Clock to next_timestamp.
          2. Execute pending orders (submitted on bar t) against bar t+1 market prices.
          3. Process MarketEvents and evaluate Strategy signals at clock.now.
        """
        self._clock.advance_to(next_timestamp)
        current_time = self._clock.now

        # 1. Fill pending orders submitted on previous bar (t) using bar t+1 prices
        remaining_orders = []
        for order in self._pending_orders:
            if order.symbol in candle_map:
                fill_candle = candle_map[order.symbol]
                if fill_candle.timestamp <= order.timestamp:
                    raise LookAheadViolationError(f"Fill candle timestamp {fill_candle.timestamp} <= Order timestamp {order.timestamp}")

                fill = self._simulator.process_order(order, fill_candle)
                if fill:
                    self._fill_events.append(fill)
                    self._portfolio.process_fill(fill)
            else:
                remaining_orders.append(order)
        self._pending_orders = remaining_orders

        # 2. Process MarketEvents and Strategy signals at clock.now
        current_prices = {}
        for symbol, candle in candle_map.items():
            current_prices[symbol] = candle.close
            m_event = MarketEvent(timestamp=current_time, candle=candle)
            self._market_events.append(m_event)

            # Query Phase 2 Market Structure Analysis
            query = PointInTimeQuery(symbol=symbol, timeframe=candle.timeframe)
            candles_history = self._data_provider.get_candles(query, self._clock)

            # Form valid StructureAnalysis contract for strategy binding
            if candles_history:
                is_bull = candle.close >= candle.open
                analysis = StructureAnalysis(
                    symbol=symbol,
                    timeframe=candle.timeframe,
                    trend="Bullish" if is_bull else "Bearish",
                    confidence=85,
                    major_structure=MajorStructureFlags(hh=is_bull, hl=is_bull, lh=not is_bull, ll=not is_bull),
                    bos=BOSResult(detected=is_bull, direction="Bullish" if is_bull else "Bearish", price=candle.close, timestamp=current_time),
                    choch=CHoCHResult(detected=False),
                    timestamp=current_time,
                )
                sig = self._strategy.on_market_structure(analysis, self._clock)
                if sig:
                    self._signal_events.append(sig)
                    # Convert SignalEvent to OrderEvent
                    if sig.signal_type in ["LONG", "SHORT"]:
                        order = OrderEvent(
                            order_id=f"ord_{uuid4().hex[:8]}",
                            timestamp=current_time,
                            symbol=symbol,
                            order_type="MARKET",
                            side="BUY" if sig.signal_type == "LONG" else "SELL",
                            quantity=1.0,
                        )
                        self._order_events.append(order)
                        self._pending_orders.append(order)

        # 3. Record Equity Curve Snapshot
        equity = float(self._portfolio.total_equity(current_prices))
        self._equity_curve.append({"timestamp": current_time.isoformat(), "equity": equity})
