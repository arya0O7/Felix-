"""Test configuration and shared fixtures.

Fixtures defined here are automatically available to all tests in the
project. We use pytest fixtures to manage test database sessions and
HTTP clients.
"""

import asyncio
from collections.abc import AsyncGenerator
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.events.bus import EventBus
from app.market_data.events import MarketDataEventPublisher
from app.market_data.providers.mock import MockProvider
from app.market_data.schemas import Candle


@pytest.fixture
def event_bus() -> EventBus:
    """Provide a fresh event bus for each test."""
    return EventBus()


@pytest.fixture
def mock_provider() -> MockProvider:
    """Provide a connected MockProvider."""
    return MockProvider(base_price=1.1000, amplitude=0.0050)


@pytest.fixture
def sample_candle() -> Candle:
    """Provide a valid sample candle."""
    return Candle(
        symbol="EURUSD",
        timeframe="M15",
        timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        open=1.10000,
        high=1.10200,
        low=1.09800,
        close=1.10100,
        volume=1500.0,
        provider="mock",
    )


@pytest.fixture
def sample_candles() -> list[Candle]:
    """Provide a batch of valid sample candles."""
    base_time = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    return [
        Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime(
                base_time.year, base_time.month, base_time.day,
                base_time.hour + i // 4, (base_time.minute + 15 * (i % 4)) % 60,
                tzinfo=timezone.utc,
            ),
            open=1.10000 + i * 0.00010,
            high=1.10200 + i * 0.00010,
            low=1.09800 + i * 0.00010,
            close=1.10100 + i * 0.00010,
            volume=1500.0 + i * 100,
            provider="mock",
        )
        for i in range(20)
    ]


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing endpoints.

    The client is bound to the FastAPI app using ASGITransport, allowing
    us to test the full request/response cycle without starting a server.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
