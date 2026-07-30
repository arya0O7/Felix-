"""Tests for ScenarioRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.models.base import Base
from app.scenarios.repository import ScenarioRepository
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioStatus,
    ScenarioType,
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
    return ScenarioRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_scenarios(
    session: AsyncSession, repo: ScenarioRepository
):
    ts = datetime.now(timezone.utc)
    sc = ScenarioItem(
        id="s1",
        symbol="XAUUSD",
        timeframe="M15",
        title="Bullish Breakout",
        type=ScenarioType.BREAKOUT,
        status=ScenarioStatus.ACTIVE,
        probability=0.75,
        confidence=85,
        expected_move_percent=1.8,
        expected_duration="2 hours",
        trigger_conditions=["Close above high"],
        invalidation_conditions=["Close below low"],
        supporting_evidence=["BOS"],
        risk_level="Medium",
        timestamp=ts,
    )

    saved = await repo.save_scenarios([sc])
    assert saved == 1

    fetched = await repo.get_active_scenarios("XAUUSD", "M15")
    assert len(fetched) == 1
    assert fetched[0].id == "s1"
    assert fetched[0].title == "Bullish Breakout"

    by_id = await repo.get_scenario_by_id("s1")
    assert by_id is not None
    assert by_id.id == "s1"

    await repo.save_timeline_entry(
        scenario_id="s1",
        symbol="XAUUSD",
        timeframe="M15",
        event_type="CREATED",
        new_status="Active",
        new_probability=0.75,
        reason="Initial creation",
    )

    history = await repo.get_timeline_history("XAUUSD", "M15")
    assert len(history) == 1
    assert history[0]["scenario_id"] == "s1"
