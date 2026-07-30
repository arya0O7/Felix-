"""Tests for DecisionRepository using SQLite in-memory database."""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.decision.repository import DecisionRepository
from app.models.base import Base
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionLifecycleStatus,
    DecisionState,
    TradeCandidate,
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
    return DecisionRepository(session)


@pytest.mark.asyncio
async def test_save_and_get_decision(
    session: AsyncSession, repo: DecisionRepository
):
    ts = datetime.now(timezone.utc)
    candidate = TradeCandidate(
        candidate_id="c1",
        symbol="XAUUSD",
        timeframe="M15",
        direction="Bullish",
        scenario_title="Bullish Breakout",
        entry_zone="Discount Order Block",
        timestamp=ts,
    )
    item = DecisionItem(
        decision_id="d1",
        symbol="XAUUSD",
        timeframe="M15",
        status=DecisionState.TRADE_CANDIDATE,
        lifecycle_status=DecisionLifecycleStatus.CREATED,
        selected_scenario="Bullish Breakout",
        opportunity_score=85.0,
        decision_confidence=90,
        summary="Trade Candidate Created",
        explanation=["Bullish BOS"],
        trade_candidate=candidate,
        timestamp=ts,
    )

    await repo.save_decision(item)

    latest = await repo.get_latest_decision("XAUUSD", "M15")
    assert latest is not None
    assert latest.decision_id == "d1"
    assert latest.status == "TRADE_CANDIDATE"

    active = await repo.get_active_decisions("XAUUSD", "M15")
    assert len(active) == 1

    candidates = await repo.get_trade_candidates("XAUUSD", "M15")
    assert len(candidates) == 1
    assert candidates[0].candidate_id == "c1"

    await repo.save_timeline_entry(
        decision_id="d1",
        symbol="XAUUSD",
        timeframe="M15",
        event_type="CREATED",
        new_status="TRADE_CANDIDATE",
        new_score=85.0,
        reason="Evaluated",
    )
    history = await repo.get_decision_history("XAUUSD", "M15")
    assert len(history) == 1
    assert history[0]["decision_id"] == "d1"
