"""Test configuration and shared fixtures.

Fixtures defined here are automatically available to all tests in the
project. We use pytest fixtures to manage test database sessions and
HTTP clients.
"""

from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.v1.endpoints.auth import DEV_PERMISSIONS
from app.core.security import create_access_token
from app.events.bus import EventBus
from app.main import app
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
        timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=UTC),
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
    base_time = datetime(2024, 1, 15, 10, 0, tzinfo=UTC)
    return [
        Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime(
                base_time.year, base_time.month, base_time.day,
                base_time.hour + i // 4, (base_time.minute + 15 * (i % 4)) % 60,
                tzinfo=UTC,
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


@pytest.fixture
def auth_token() -> str:
    """Mint a real JWT carrying every permission the API defines.

    ``api_v1_router`` gates every route on ``get_current_principal``, which
    raises if you try to disable it, so an unauthenticated client receives 401
    from every ``/api/v1/*`` route. Signing a genuine token keeps the tests on
    the production auth path instead of overriding the dependency away.
    """
    return create_access_token(
        subject="pytest",
        role="admin",
        permissions=list(DEV_PERMISSIONS),
    )


@pytest.fixture
def auth_headers(auth_token: str) -> dict[str, str]:
    """Authorization header for an all-permissions test principal."""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest_asyncio.fixture
async def client(auth_headers: dict[str, str]) -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing endpoints.

    The client is bound to the FastAPI app using ASGITransport, allowing
    us to test the full request/response cycle without starting a server.
    Requests carry a bearer token, since every ``/api/v1/*`` route requires one.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers
    ) as ac:
        yield ac
