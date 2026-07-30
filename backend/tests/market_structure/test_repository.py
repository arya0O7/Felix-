"""Tests for MarketStructureRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.market_structure.repository import MarketStructureRepository
from app.models.base import Base
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
    SwingPoint,
)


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
    return MarketStructureRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_swings(
    session: AsyncSession, repo: MarketStructureRepository
):
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    swing = SwingPoint(
        id="s1",
        symbol="XAUUSD",
        timeframe="M15",
        swing_type="HIGH",
        level="MAJOR",
        price=2000.0,
        timestamp=ts,
    )
    saved = await repo.save_swings([swing])
    assert saved == 1

    fetched = await repo.get_swings("XAUUSD", "M15")
    assert len(fetched) == 1
    assert fetched[0].id == "s1"
    assert fetched[0].price == 2000.0


@pytest.mark.asyncio
async def test_save_and_get_snapshot(
    session: AsyncSession, repo: MarketStructureRepository
):
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    analysis = StructureAnalysis(
        symbol="XAUUSD",
        timeframe="M15",
        trend="Bullish",
        confidence=91,
        major_structure=MajorStructureFlags(hh=True, hl=True),
        bos=BOSResult(detected=True, direction="Bullish", price=2005.0),
        choch=CHoCHResult(detected=False),
        latest_swing_high=2010.0,
        latest_swing_low=1990.0,
        timestamp=ts,
    )

    await repo.save_snapshot(analysis)
    latest = await repo.get_latest_snapshot("XAUUSD", "M15")

    assert latest is not None
    assert latest.symbol == "XAUUSD"
    assert latest.trend == "Bullish"
    assert latest.confidence == 91
    assert latest.major_structure.hh is True
