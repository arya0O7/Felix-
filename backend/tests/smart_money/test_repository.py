"""Tests for SmartMoneyRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.models.base import Base
from app.shared.contracts.smart_money import OrderBlock
from app.smart_money.repository import SmartMoneyRepository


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
    return SmartMoneyRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_order_blocks(
    session: AsyncSession, repo: SmartMoneyRepository
):
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    ob = OrderBlock(
        id="ob1",
        symbol="XAUUSD",
        timeframe="M15",
        type="Bullish",
        price_top=2000.0,
        price_bottom=1990.0,
        creation_timestamp=ts,
    )

    saved = await repo.save_order_blocks([ob])
    assert saved == 1

    fetched = await repo.get_order_blocks("XAUUSD", "M15")
    assert len(fetched) == 1
    assert fetched[0].id == "ob1"
    assert fetched[0].price_top == 2000.0
