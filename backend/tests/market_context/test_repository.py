"""Tests for MarketContextRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.market_context.engine import MarketContextEngine
from app.market_context.repository import MarketContextRepository
from app.models.base import Base
from app.shared.contracts.candle import Candle


@pytest_asyncio.fixture
async def sqlite_engine():
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def session(sqlite_engine):
    session_factory = async_sessionmaker(
        sqlite_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as sess:
        yield sess


@pytest_asyncio.fixture
async def repo(session: AsyncSession):
    return MarketContextRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_snapshot(
    session: AsyncSession, repo: MarketContextRepository
):
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    engine = MarketContextEngine()
    candle = Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=2000.0,
        high=2005.0,
        low=1995.0,
        close=2002.0,
        volume=100.0,
    )
    res = engine.add_candle(candle)

    await repo.save_snapshot(res)

    fetched = await repo.get_latest_snapshot("XAUUSD", "M15")
    assert fetched is not None
    assert fetched.symbol == "XAUUSD"
    assert fetched.market_context.overall_score >= 0
