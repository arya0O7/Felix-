"""Market Data module — public API for the market data engine.

This package provides the complete market data pipeline:
  - Provider abstraction (MT5, Mock, future providers)
  - Connection management with health monitoring
  - Symbol discovery and caching
  - Historical data downloading with validation
  - Live candle streaming
  - Timeframe aggregation
  - Candle storage in PostgreSQL
  - Event publishing for downstream engines
"""

from app.market_data.connection_manager import ConnectionManager
from app.market_data.events import MarketDataEventPublisher
from app.market_data.historical import HistoricalDownloader
from app.market_data.normalizer import normalize_candle, normalize_candles
from app.market_data.providers.base import BaseProvider
from app.market_data.providers.mock import MockProvider
from app.market_data.repository import CandleRepository
from app.market_data.schemas import (
    Candle,
    CandleQuery,
    DownloadRequest,
    DownloadResult,
    ProviderStatus,
    StreamSubscription,
    SymbolInfo,
)
from app.market_data.service import MarketDataService
from app.market_data.stream import LiveCandleStream
from app.market_data.symbol_manager import SymbolManager
from app.market_data.timeframe import Timeframe
from app.market_data.validator import validate_candle, validate_candles

__all__ = [
    "BaseProvider",
    "Candle",
    "CandleQuery",
    "CandleRepository",
    "ConnectionManager",
    "DownloadRequest",
    "DownloadResult",
    "HistoricalDownloader",
    "LiveCandleStream",
    "MarketDataEventPublisher",
    "MarketDataService",
    "MockProvider",
    "ProviderStatus",
    "StreamSubscription",
    "SymbolInfo",
    "SymbolManager",
    "Timeframe",
    "normalize_candle",
    "normalize_candles",
    "validate_candle",
    "validate_candles",
]
