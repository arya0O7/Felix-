"""Base provider interface for market data sources.

Architectural decision: We use an abstract base class (ABC) to define
the provider contract. Every data source (MT5, Binance, OANDA, etc.)
must implement this interface. This ensures:

1. The rest of the system is completely decoupled from any specific provider
2. New providers can be added by implementing this interface only
3. Providers can be swapped at runtime without changing consuming code
4. Testing is straightforward — just mock the abstract interface

The interface is intentionally narrow. Provider-specific features (e.g.,
MT5's symbol search, Binance's WebSocket channels) are handled by
provider-specific subclasses without polluting the base contract.
"""

from abc import ABC, abstractmethod
from datetime import datetime

from app.market_data.schemas import Candle, SymbolInfo


class BaseProvider(ABC):
    """Abstract interface that all market data providers must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this provider (e.g., 'mt5', 'binance')."""
        ...

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the data source.

        Raises:
            ConnectionError: If the connection cannot be established.
        """
        ...

    @abstractmethod
    async def disconnect(self) -> None:
        """Gracefully close the connection to the data source."""
        ...

    @abstractmethod
    async def is_connected(self) -> bool:
        """Check if the provider connection is alive."""
        ...

    @abstractmethod
    async def get_symbols(self) -> list[SymbolInfo]:
        """Fetch all available symbols from the provider.

        Returns:
            List of SymbolInfo with full metadata for each symbol.
        """
        ...

    @abstractmethod
    async def get_symbol_info(self, symbol: str) -> SymbolInfo | None:
        """Fetch metadata for a specific symbol.

        Returns:
            SymbolInfo if found, None if the symbol doesn't exist.
        """
        ...

    @abstractmethod
    async def get_historical_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[Candle]:
        """Fetch historical OHLCV candle data.

        Args:
            symbol: Trading symbol (e.g., "EURUSD").
            timeframe: Candle timeframe (e.g., "M15", "H1").
            start: Start of the time range (inclusive).
            end: End of the time range (inclusive).

        Returns:
            List of Candle objects sorted by timestamp ascending.

        Raises:
            ConnectionError: If the provider is disconnected.
            ValueError: If the symbol or timeframe is invalid.
        """
        ...

    @abstractmethod
    async def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        """Fetch the most recent completed candle for a symbol.

        Returns:
            The latest completed Candle, or None if no data is available.
        """
        ...
