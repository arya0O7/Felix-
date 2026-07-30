"""Tests for EvidenceRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.evidence.repository import EvidenceRepository
from app.models.base import Base
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem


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
    return EvidenceRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_evidence(
    session: AsyncSession, repo: EvidenceRepository
):
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    item = EvidenceItem(
        id="e1",
        category="SmartMoney",
        name="Fresh Bullish OB",
        direction="Bullish",
        strength=85,
        confidence=90,
        weight=0.30,
        reason="Fresh OB",
        timestamp=ts,
        timeframe="M15",
    )

    saved = await repo.save_evidence_items([item])
    assert saved == 1

    fetched = await repo.get_active_evidence("XAUUSD", "M15")
    assert len(fetched) == 1
    assert fetched[0].id == "e1"
    assert fetched[0].name == "Fresh Bullish OB"

    snapshot = CompositeEvidenceSnapshot(
        symbol="XAUUSD",
        timeframe="M15",
        bullish_score=85,
        bearish_score=20,
        neutral_score=10,
        active_evidence=1,
        top_evidence=[item],
        timestamp=ts,
    )
    await repo.save_composite_snapshot(snapshot)

    latest_comp = await repo.get_latest_composite("XAUUSD", "M15")
    assert latest_comp is not None
    assert latest_comp.bullish_score == 85
