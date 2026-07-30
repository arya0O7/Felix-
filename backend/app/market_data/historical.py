"""Historical Downloader — orchestrates downloading and storing historical data.

Architectural decision: The downloader coordinates the full pipeline:
  1. Fetch candles from the provider
  2. Validate data quality
  3. Normalize to canonical format
  4. Detect and report gaps
  5. Store in PostgreSQL via the repository
  6. Publish NEW_CANDLE events for each stored candle

This ensures every candle that enters the system goes through the same
quality pipeline regardless of its source. The downloader operates in
batches to handle large date ranges without excessive memory usage.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from app.market_data.normalizer import normalize_candle
from app.market_data.providers.base import BaseProvider
from app.market_data.repository import CandleRepository
from app.market_data.schemas import DownloadRequest, DownloadResult
from app.market_data.validator import detect_gaps, validate_candle

logger = logging.getLogger(__name__)

# Maximum candles per batch to prevent memory issues
DEFAULT_BATCH_SIZE = 5000


class HistoricalDownloader:
    """Orchestrates downloading, validating, and storing historical data.

    Usage:
        downloader = HistoricalDownloader(provider, repository, publisher)
        result = await downloader.download(request)
    """

    def __init__(
        self,
        provider: BaseProvider,
        repository: CandleRepository,
        event_publisher: object | None = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        self._provider = provider
        self._repository = repository
        self._event_publisher = event_publisher
        self._batch_size = batch_size

    async def download(self, request: DownloadRequest) -> DownloadResult:
        """Download historical candles for a symbol/timeframe range.

        Pipeline:
          1. Fetch raw candles from the provider
          2. Normalize each candle
          3. Validate each candle (reject invalid ones)
          4. Store valid candles via the repository (upsert)
          5. Publish NEW_CANDLE events
          6. Detect gaps for reporting

        Returns:
            DownloadResult with statistics about the download.
        """
        logger.info(
            "Starting download: %s %s %s to %s",
            request.symbol,
            request.timeframe,
            request.start.isoformat(),
            request.end.isoformat(),
        )

        # Fetch all candles from provider
        raw_candles = await self._provider.get_historical_candles(
            symbol=request.symbol,
            timeframe=request.timeframe,
            start=request.start,
            end=request.end,
        )

        total_downloaded = len(raw_candles)
        logger.info("Fetched %d raw candles from provider", total_downloaded)

        # Normalize and validate
        valid_candles = []
        for raw in raw_candles:
            normalized = normalize_candle(raw)
            validation = validate_candle(normalized)
            if validation.is_valid:
                valid_candles.append(normalized)

        # Batch upsert to database
        stored_count = 0
        for i in range(0, len(valid_candles), self._batch_size):
            batch = valid_candles[i : i + self._batch_size]
            count = await self._repository.upsert_many(batch)
            stored_count += count

        # Publish events for each stored candle
        if self._event_publisher is not None:
            for candle in valid_candles:
                await self._event_publisher.publish_new_candle(
                    symbol=candle.symbol,
                    timeframe=candle.timeframe,
                    timestamp=candle.timestamp,
                    open_price=candle.open,
                    high=candle.high,
                    low=candle.low,
                    close=candle.close,
                    volume=candle.volume,
                    provider=candle.provider,
                )

        # Detect gaps
        interval = self._get_interval_seconds(request.timeframe)
        gaps = detect_gaps(valid_candles, interval)

        result = DownloadResult(
            symbol=request.symbol,
            timeframe=request.timeframe,
            candles_downloaded=total_downloaded,
            candles_stored=stored_count,
            gaps_found=len(gaps),
            start=request.start,
            end=request.end,
            provider=request.provider,
        )

        logger.info(
            "Download complete: %d fetched, %d stored, %d gaps",
            result.candles_downloaded,
            result.candles_stored,
            result.gaps_found,
        )

        return result

    async def download_range(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        provider_name: str = "mt5",
    ) -> DownloadResult:
        """Convenience method to download without creating a DownloadRequest."""
        request = DownloadRequest(
            symbol=symbol,
            timeframe=timeframe,
            start=start,
            end=end,
            provider=provider_name,
        )
        return await self.download(request)

    @staticmethod
    def _get_interval_seconds(timeframe: str) -> int:
        """Get expected interval in seconds for gap detection."""
        mapping = {
            "M1": 60, "M5": 300, "M15": 900, "M30": 1800,
            "H1": 3600, "H4": 14400, "D1": 86400,
            "W1": 604800, "MN1": 2592000,
        }
        return mapping.get(timeframe, 900)
