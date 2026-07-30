"""MT5 market data provider implementation.

This module wraps the MetaTrader 5 Python API behind our BaseProvider
interface. It converts MT5-specific data structures into our canonical
Pydantic schemas.

Architectural decision: MT5 is the primary data source for Hermes X.
We isolate all MT5-specific logic behind this provider so that:
  1. The rest of the system never imports MetaTrader5
  2. We can test the full pipeline without MT5 installed (via mock provider)
  3. Other providers can be added by implementing BaseProvider

The MT5 Python package is imported lazily to prevent import errors in
environments where MT5 is not installed (e.g., CI, Docker on Linux).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from app.market_data.providers.base import BaseProvider
from app.market_data.schemas import Candle, SymbolInfo

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

# Lazy import for MetaTrader5 — prevents ImportError in non-MT5 environments
_MT5: Any = None


def _import_mt5() -> Any:
    """Lazily import MetaTrader5 module.

    Returns the module if available, None otherwise. Callers must check
    for None and raise appropriate errors.
    """
    global _MT5  # noqa: PLW0603
    if _MT5 is None:
        try:
            import MetaTrader5 as mt5  # noqa: F401, PLC0415

            _MT5 = mt5
        except ImportError:
            logger.warning(
                "MetaTrader5 package not installed. "
                "MT5 provider will not be available."
            )
    return _MT5


# MT5 timeframe constant mapping
MT5_TIMEFRAME_MAP: dict[str, int] = {
    "M1": 1,
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "H1": 16385,
    "H4": 16388,
    "D1": 16408,
    "W1": 32769,
    "MN1": 49153,
}


class MT5Provider(BaseProvider):
    """MetaTrader 5 data provider.

    Implements BaseProvider to provide symbol discovery, historical data
    retrieval, and connection management for MT5 terminals.

    Usage:
        provider = MT5Provider(path="C:\\...\\terminal64.exe")
        await provider.connect()
        symbols = await provider.get_symbols()
        candles = await provider.get_historical_candles(
            "EURUSD", "M15", start, end
        )
        await provider.disconnect()
    """

    def __init__(
        self,
        path: str | None = None,
        timeout: int = 10000,
    ) -> None:
        """
        Args:
            path: Path to the MT5 terminal executable. If None, MT5
                  uses its default terminal path.
            timeout: Connection timeout in milliseconds.
        """
        self._path = path
        self._timeout = timeout
        self._connected = False

    @property
    def name(self) -> str:
        return "mt5"

    async def connect(self) -> None:
        """Initialize connection to the MT5 terminal.

        Raises:
            ConnectionError: If MT5 package is not installed or connection fails.
        """
        mt5 = _import_mt5()
        if mt5 is None:
            raise ConnectionError(
                "MetaTrader5 package is not installed. "
                "Install it with: pip install MetaTrader5"
            )

        kwargs: dict[str, Any] = {}
        if self._path:
            kwargs["path"] = self._path
        kwargs["timeout"] = self._timeout

        initialized = mt5.initialize(**kwargs)
        if not initialized:
            error = mt5.last_error()
            raise ConnectionError(
                f"Failed to initialize MT5: {error}"
            )

        self._connected = True
        logger.info("MT5 connection established")

    async def disconnect(self) -> None:
        """Shut down the MT5 terminal connection."""
        mt5 = _import_mt5()
        if mt5 is not None and self._connected:
            mt5.shutdown()
            self._connected = False
            logger.info("MT5 connection closed")

    async def is_connected(self) -> bool:
        """Check if the MT5 terminal connection is active."""
        mt5 = _import_mt5()
        if mt5 is None or not self._connected:
            return False
        info = mt5.terminal_info()
        if info is None:
            self._connected = False
            return False
        return bool(info.connected)

    async def get_symbols(self) -> list[SymbolInfo]:
        """Fetch all symbols available in the MT5 terminal.

        Returns:
            List of SymbolInfo for every symbol in the market watch.
        """
        mt5 = _import_mt5()
        if mt5 is None:
            return []

        symbols_raw = mt5.symbols_get()
        if symbols_raw is None:
            return []

        return [self._convert_symbol(s) for s in symbols_raw]

    async def get_symbol_info(self, symbol: str) -> SymbolInfo | None:
        """Fetch metadata for a specific MT5 symbol.

        Returns:
            SymbolInfo if the symbol exists, None otherwise.
        """
        mt5 = _import_mt5()
        if mt5 is None:
            return None

        info = mt5.symbol_info(symbol)
        if info is None:
            return None

        return self._convert_symbol(info)

    async def get_historical_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[Candle]:
        """Fetch historical OHLCV candles from MT5.

        Args:
            symbol: Trading symbol (e.g., "EURUSD").
            timeframe: Timeframe string (e.g., "M15", "H1").
            start: Start datetime (inclusive).
            end: End datetime (inclusive).

        Returns:
            List of Candle objects sorted by timestamp ascending.

        Raises:
            ConnectionError: If MT5 is not connected.
            ValueError: If the timeframe is invalid.
        """
        mt5 = _import_mt5()
        if mt5 is None:
            return []

        mt5_tf = MT5_TIMEFRAME_MAP.get(timeframe)
        if mt5_tf is None:
            msg = f"Invalid MT5 timeframe: {timeframe}"
            raise ValueError(msg)

        rates = mt5.copy_rates_range(symbol, mt5_tf, start, end)
        if rates is None or len(rates) == 0:
            return []

        return [self._convert_bar(symbol, timeframe, bar) for bar in rates]

    async def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        """Fetch the most recent completed candle from MT5.

        Uses copy_rates_from_pos with pos=1 to get the last completed
        candle (pos=0 is the currently forming candle).

        Returns:
            The latest completed Candle, or None if no data exists.
        """
        mt5 = _import_mt5()
        if mt5 is None:
            return None

        mt5_tf = MT5_TIMEFRAME_MAP.get(timeframe)
        if mt5_tf is None:
            msg = f"Invalid MT5 timeframe: {timeframe}"
            raise ValueError(msg)

        rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 1, 1)
        if rates is None or len(rates) == 0:
            return None

        return self._convert_bar(symbol, timeframe, rates[0])

    def _convert_symbol(self, mt5_symbol: Any) -> SymbolInfo:
        """Convert an MT5 symbol object to our canonical SymbolInfo."""
        return SymbolInfo(
            name=mt5_symbol.name,
            description=getattr(mt5_symbol, "description", ""),
            category=getattr(mt5_symbol, "path", "").split("\\")[-1]
            if getattr(mt5_symbol, "path", None)
            else "",
            exchange=getattr(mt5_symbol, "exchange", ""),
            digits=getattr(mt5_symbol, "digits", 5),
            point=getattr(mt5_symbol, "point", 0.00001),
            contract_size=getattr(mt5_symbol, "trade_contract_size", 100000.0),
            min_volume=getattr(mt5_symbol, "volume_min", 0.01),
            max_volume=getattr(mt5_symbol, "volume_max", 100000.0),
            volume_step=getattr(mt5_symbol, "volume_step", 0.01),
            spread=float(getattr(mt5_symbol, "spread", 0)),
        )

    def _convert_bar(
        self, symbol: str, timeframe: str, bar: Any
    ) -> Candle:
        """Convert an MT5 bar tuple to our canonical Candle schema.

        MT5 returns bars as numpy structured arrays with fields:
        time, open, high, low, close, tick_volume, spread, real_volume
        """
        timestamp = datetime.fromtimestamp(bar["time"], tz=timezone.utc)
        return Candle(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=timestamp,
            open=float(bar["open"]),
            high=float(bar["high"]),
            low=float(bar["low"]),
            close=float(bar["close"]),
            volume=float(bar["tick_volume"]),
            provider="mt5",
        )
