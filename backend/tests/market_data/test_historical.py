"""Tests for the Historical Downloader."""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

from app.market_data.events import MarketDataEventPublisher
from app.market_data.historical import HistoricalDownloader
from app.market_data.providers.mock import MockProvider
from app.market_data.repository import CandleRepository
from app.market_data.schemas import DownloadRequest


@pytest.fixture
async def downloader() -> HistoricalDownloader:
    provider = MockProvider(base_price=1.1000, amplitude=0.0050)
    await provider.connect()

    # Mock repository that records upsert calls
    repository = AsyncMock(spec=CandleRepository)
    repository.upsert_many = AsyncMock(return_value=10)

    # Mock event publisher
    event_publisher = AsyncMock(spec=MarketDataEventPublisher)
    event_publisher.publish_new_candle = AsyncMock()
    event_publisher.publish_download_completed = AsyncMock()

    return HistoricalDownloader(
        provider=provider,
        repository=repository,
        event_publisher=event_publisher,
    )


class TestHistoricalDownloader:
    """Test historical data download pipeline."""

    @pytest.mark.asyncio
    async def test_download_basic(self, downloader: HistoricalDownloader) -> None:
        request = DownloadRequest(
            symbol="EURUSD",
            timeframe="M15",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc),
        )
        result = await downloader.download(request)

        assert result.symbol == "EURUSD"
        assert result.timeframe == "M15"
        assert result.candles_downloaded > 0
        assert result.candles_stored > 0
        assert result.provider == "mt5"

    @pytest.mark.asyncio
    async def test_download_large_range(self, downloader: HistoricalDownloader) -> None:
        request = DownloadRequest(
            symbol="EURUSD",
            timeframe="H1",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 7, tzinfo=timezone.utc),
        )
        result = await downloader.download(request)
        assert result.candles_downloaded > 0

    @pytest.mark.asyncio
    async def test_download_calls_repository(self, downloader: HistoricalDownloader) -> None:
        request = DownloadRequest(
            symbol="EURUSD",
            timeframe="M15",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 1, 0, 30, tzinfo=timezone.utc),
        )
        await downloader.download(request)
        downloader._repository.upsert_many.assert_called()

    @pytest.mark.asyncio
    async def test_download_publishes_events(self, downloader: HistoricalDownloader) -> None:
        request = DownloadRequest(
            symbol="EURUSD",
            timeframe="M15",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 1, 0, 30, tzinfo=timezone.utc),
        )
        await downloader.download(request)
        downloader._event_publisher.publish_new_candle.assert_called()

    @pytest.mark.asyncio
    async def test_download_convenience_method(self, downloader: HistoricalDownloader) -> None:
        result = await downloader.download_range(
            symbol="GBPUSD",
            timeframe="H1",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 1, 2, 0, tzinfo=timezone.utc),
        )
        assert result.symbol == "GBPUSD"
