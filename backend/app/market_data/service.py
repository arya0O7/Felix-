"""Market Data Service — top-level orchestrator for the market data engine.

Architectural decision: The MarketDataService is the single entry point
for all market data operations. It composes the ConnectionManager,
SymbolManager, HistoricalDownloader, LiveCandleStream, and
CandleRepository into a unified interface. This follows the Facade pattern:

  - API endpoints call the service, never individual components
  - The service coordinates the lifecycle of all sub-components
  - Dependencies are injected via the constructor for testability

The service is designed to be instantiated once during application startup
and injected into API endpoints via FastAPI's dependency injection system.
"""

from __future__ import annotations

import contextvars
import logging
from datetime import datetime

from app.events.bus import EventBus
from app.market_data.connection_manager import ConnectionManager
from app.market_data.events import MarketDataEventPublisher
from app.market_data.historical import HistoricalDownloader
from app.market_data.normalizer import normalize_candles
from app.market_data.providers.base import BaseProvider
from app.market_data.repository import CandleRepository
from app.market_data.schemas import (
    Candle,
    CandleQuery,
    DownloadRequest,
    DownloadResult,
    ProviderStatus,
    SymbolInfo,
)
from app.market_data.stream import LiveCandleStream
from app.market_data.symbol_manager import SymbolManager

logger = logging.getLogger(__name__)


_repository_var: contextvars.ContextVar[CandleRepository | None] = contextvars.ContextVar("repository", default=None)
_downloader_var: contextvars.ContextVar[HistoricalDownloader | None] = contextvars.ContextVar("downloader", default=None)


class MarketDataService:
    """Unified interface for all market data operations.

    Usage:
        service = MarketDataService(event_bus=event_bus)
        service.register_provider(mt5_provider)
        await service.connect()
        symbols = await service.get_symbols()
        result = await service.download_history(request)
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._connection_manager = ConnectionManager()
        self._event_publisher = MarketDataEventPublisher(event_bus)
        self._symbol_managers: dict[str, SymbolManager] = {}
        self._live_streams: dict[str, LiveCandleStream] = {}

    @property
    def repository(self) -> CandleRepository | None:
        """Get the current request-scoped repository."""
        return _repository_var.get()

    @property
    def downloader(self) -> HistoricalDownloader | None:
        """Get the current request-scoped downloader."""
        return _downloader_var.get()

    def register_provider(self, provider: BaseProvider) -> None:
        """Register a data provider with the service.

        Also creates a SymbolManager for the provider.
        """
        self._connection_manager.register_provider(provider)
        self._symbol_managers[provider.name] = SymbolManager(provider)
        self._live_streams[provider.name] = LiveCandleStream(
            provider=provider,
            event_publisher=self._event_publisher,
        )

    def set_repository(self, repository: CandleRepository) -> None:
        """Set the candle repository for database operations.

        Must be called before any download or query operations.
        """
        _repository_var.set(repository)
        # Create downloader with first registered provider
        if self._connection_manager.provider_names:
            provider_name = self._connection_manager.provider_names[0]
            provider = self._connection_manager.get_provider(provider_name)
            downloader = HistoricalDownloader(
                provider=provider,
                repository=repository,
                event_publisher=self._event_publisher,
            )
            _downloader_var.set(downloader)

    async def connect(self) -> None:
        """Connect all registered providers."""
        await self._connection_manager.connect_all()

        # Refresh symbol caches for connected providers
        for name, manager in self._symbol_managers.items():
            if self._connection_manager.is_connected(name):
                await manager.refresh()

        # Publish provider status events
        statuses = await self._connection_manager.check_all_health()
        for status in statuses:
            await self._event_publisher.publish_provider_status_changed(
                provider=status.provider,
                connected=status.connected,
                error=status.error,
            )

    async def disconnect(self) -> None:
        """Disconnect all providers and stop streams."""
        for stream in self._live_streams.values():
            await stream.stop()
        await self._connection_manager.disconnect_all()

    # --- Symbol Operations ---

    async def get_symbols(self, provider_name: str | None = None) -> list[SymbolInfo]:
        """Get all available symbols from a provider.

        Args:
            provider_name: Specific provider, or None for the first registered.

        Returns:
            List of SymbolInfo objects.
        """
        name = provider_name or self._first_provider_name()
        manager = self._symbol_managers.get(name)
        if manager is None:
            return []
        await manager.ensure_fresh()
        return manager.get_all_symbols()

    async def get_symbol(
        self, symbol_name: str, provider_name: str | None = None
    ) -> SymbolInfo | None:
        """Look up a specific symbol by name."""
        name = provider_name or self._first_provider_name()
        manager = self._symbol_managers.get(name)
        if manager is None:
            return None
        await manager.ensure_fresh()
        return manager.get_symbol(symbol_name)

    async def search_symbols(
        self, query: str, provider_name: str | None = None
    ) -> list[SymbolInfo]:
        """Search symbols by name or description."""
        name = provider_name or self._first_provider_name()
        manager = self._symbol_managers.get(name)
        if manager is None:
            return []
        await manager.ensure_fresh()
        return manager.search_symbols(query)

    # --- Historical Data ---

    async def download_history(
        self, request: DownloadRequest
    ) -> DownloadResult:
        """Download and store historical candle data.

        Returns a DownloadResult with statistics about the download.
        """
        if self.downloader is None or self.repository is None:
            msg = "Repository not configured. Call set_repository() first."
            raise RuntimeError(msg)

        result = await self.downloader.download(request)

        # Publish download completed event
        await self._event_publisher.publish_download_completed(
            symbol=result.symbol,
            timeframe=result.timeframe,
            candles_count=result.candles_stored,
            provider=result.provider,
        )

        return result

    # --- Candle Queries ---

    async def get_candles(self, query: CandleQuery) -> list[Candle]:
        """Query stored candles from the database."""
        if self.repository is None:
            return []

        return await self.repository.get_candles(
            symbol=query.symbol,
            timeframe=query.timeframe,
            start=query.start,
            end=query.end,
            limit=query.limit,
            order=query.order,
        )

    async def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        """Get the most recent stored candle for a symbol/timeframe."""
        if self.repository is None:
            return None
        return await self.repository.get_latest_candle(symbol, timeframe)

    async def get_candle_count(
        self, symbol: str, timeframe: str
    ) -> int:
        """Count stored candles for a symbol/timeframe."""
        if self.repository is None:
            return 0
        return await self.repository.get_candle_count(symbol, timeframe)

    # --- Live Streaming ---

    def subscribe_live(
        self, symbol: str, timeframe: str, provider_name: str | None = None
    ) -> str:
        """Subscribe to live candle updates."""
        name = provider_name or self._first_provider_name()
        stream = self._live_streams.get(name)
        if stream is None:
            msg = f"No stream for provider '{name}'"
            raise KeyError(msg)
        return stream.subscribe(symbol, timeframe, name)

    def unsubscribe_live(
        self, symbol: str, timeframe: str, provider_name: str | None = None
    ) -> None:
        """Unsubscribe from live candle updates."""
        name = provider_name or self._first_provider_name()
        stream = self._live_streams.get(name)
        if stream is not None:
            stream.unsubscribe(symbol, timeframe)

    async def start_live_stream(
        self, provider_name: str | None = None
    ) -> None:
        """Start live candle streaming for a provider."""
        name = provider_name or self._first_provider_name()
        stream = self._live_streams.get(name)
        if stream is not None:
            await stream.start()

    async def stop_live_stream(
        self, provider_name: str | None = None
    ) -> None:
        """Stop live candle streaming for a provider."""
        name = provider_name or self._first_provider_name()
        stream = self._live_streams.get(name)
        if stream is not None:
            await stream.stop()

    # --- Provider Status ---

    async def get_provider_status(
        self, provider_name: str | None = None
    ) -> ProviderStatus:
        """Get the connection status of a provider."""
        name = provider_name or self._first_provider_name()
        return await self._connection_manager.check_health(name)

    async def get_all_provider_status(self) -> list[ProviderStatus]:
        """Get connection status of all providers."""
        return await self._connection_manager.check_all_health()

    @property
    def provider_names(self) -> list[str]:
        """Names of all registered providers."""
        return self._connection_manager.provider_names

    def _first_provider_name(self) -> str:
        """Get the name of the first registered provider."""
        names = self._connection_manager.provider_names
        if not names:
            msg = "No providers registered"
            raise RuntimeError(msg)
        return names[0]
