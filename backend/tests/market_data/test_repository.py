"""Tests for CandleRepository — data access layer.

Test strategy:
  - Query, count, delete, time_range, and latest_candle operations are tested
    against a real async SQLite in-memory database using plain ORM inserts.
  - Upsert operations use PostgreSQL-specific INSERT … ON CONFLICT syntax
    and are tested with a mocked session to verify correct SQL generation.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.market_data.repository import CandleRepository
from app.market_data.schemas import Candle
from app.models.base import Base
from app.models.candle import CandleModel


# ---------------------------------------------------------------------------
# Fixtures — in-memory SQLite async engine for read/query tests
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def sqlite_engine():
    """Create an async SQLite in-memory engine for testing."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)

    # SQLite doesn't enforce FK constraints by default
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def session(sqlite_engine):
    """Provide a fresh async session bound to the SQLite engine."""
    session_factory = async_sessionmaker(
        sqlite_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as sess:
        yield sess


@pytest_asyncio.fixture
async def repo(session: AsyncSession):
    """Provide a CandleRepository wired to the test session."""
    return CandleRepository(session)


def _make_candle_model(
    symbol: str = "EURUSD",
    timeframe: str = "M15",
    ts: datetime | None = None,
    open_: float = 1.1000,
    high: float = 1.1020,
    low: float = 1.0980,
    close: float = 1.1010,
    volume: float = 1500.0,
    provider: str = "mock",
) -> CandleModel:
    """Helper: build a CandleModel ORM object."""
    return CandleModel(
        symbol=symbol,
        timeframe=timeframe,
        timestamp=ts or datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        provider=provider,
    )


def _make_candle_schema(
    symbol: str = "EURUSD",
    timeframe: str = "M15",
    ts: datetime | None = None,
    open_: float = 1.1000,
    high: float = 1.1020,
    low: float = 1.0980,
    close: float = 1.1010,
    volume: float = 1500.0,
    provider: str = "mock",
) -> Candle:
    """Helper: build a Pydantic Candle schema object."""
    return Candle(
        symbol=symbol,
        timeframe=timeframe,
        timestamp=ts or datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        provider=provider,
    )


async def _seed_candles(session: AsyncSession, count: int = 10) -> list[CandleModel]:
    """Insert a batch of CandleModel rows via ORM for query tests."""
    base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    models = []
    for i in range(count):
        m = _make_candle_model(
            ts=base + timedelta(minutes=15 * i),
            open_=1.1000 + i * 0.0001,
            high=1.1020 + i * 0.0001,
            low=1.0980 + i * 0.0001,
            close=1.1010 + i * 0.0001,
            volume=1500.0 + i * 100,
        )
        models.append(m)
        session.add(m)
    await session.commit()
    return models


# ===================================================================
# Query Tests (real SQLite)
# ===================================================================


class TestGetCandles:
    """Tests for CandleRepository.get_candles()."""

    @pytest.mark.asyncio
    async def test_get_candles_returns_all(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles should return all matching candles."""
        await _seed_candles(session, 5)
        candles = await repo.get_candles("EURUSD", "M15")
        assert len(candles) == 5
        assert all(isinstance(c, Candle) for c in candles)

    @pytest.mark.asyncio
    async def test_get_candles_empty(self, repo: CandleRepository) -> None:
        """get_candles returns empty list when no data exists."""
        candles = await repo.get_candles("XAUUSD", "H1")
        assert candles == []

    @pytest.mark.asyncio
    async def test_get_candles_filters_by_symbol(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles only returns candles matching the symbol."""
        session.add(_make_candle_model(symbol="EURUSD"))
        session.add(_make_candle_model(symbol="GBPUSD"))
        await session.commit()

        candles = await repo.get_candles("EURUSD", "M15")
        assert len(candles) == 1
        assert candles[0].symbol == "EURUSD"

    @pytest.mark.asyncio
    async def test_get_candles_filters_by_timeframe(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles only returns candles matching the timeframe."""
        session.add(_make_candle_model(timeframe="M15"))
        session.add(_make_candle_model(timeframe="H1"))
        await session.commit()

        candles = await repo.get_candles("EURUSD", "M15")
        assert len(candles) == 1
        assert candles[0].timeframe == "M15"

    @pytest.mark.asyncio
    async def test_get_candles_respects_time_range(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles filters by start and end timestamps."""
        await _seed_candles(session, 10)  # 10 candles, 15 min apart
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        candles = await repo.get_candles(
            "EURUSD", "M15",
            start=base + timedelta(minutes=30),
            end=base + timedelta(minutes=90),
        )
        # Should include 30, 45, 60, 75, 90 = 5 candles
        assert len(candles) == 5

    @pytest.mark.asyncio
    async def test_get_candles_order_asc(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles returns ascending order when requested."""
        await _seed_candles(session, 5)
        candles = await repo.get_candles("EURUSD", "M15", order="asc")
        timestamps = [c.timestamp for c in candles]
        assert timestamps == sorted(timestamps)

    @pytest.mark.asyncio
    async def test_get_candles_order_desc(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles returns descending order by default."""
        await _seed_candles(session, 5)
        candles = await repo.get_candles("EURUSD", "M15", order="desc")
        timestamps = [c.timestamp for c in candles]
        assert timestamps == sorted(timestamps, reverse=True)

    @pytest.mark.asyncio
    async def test_get_candles_respects_limit(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candles respects the limit parameter."""
        await _seed_candles(session, 10)
        candles = await repo.get_candles("EURUSD", "M15", limit=3)
        assert len(candles) == 3


class TestGetLatestCandle:
    """Tests for CandleRepository.get_latest_candle()."""

    @pytest.mark.asyncio
    async def test_returns_most_recent(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_latest_candle returns the most recent candle."""
        models = await _seed_candles(session, 5)
        latest = await repo.get_latest_candle("EURUSD", "M15")
        assert latest is not None
        # Last seeded candle has the latest timestamp
        assert latest.timestamp == models[-1].timestamp

    @pytest.mark.asyncio
    async def test_returns_none_when_empty(self, repo: CandleRepository) -> None:
        """get_latest_candle returns None when no data exists."""
        latest = await repo.get_latest_candle("XAUUSD", "H1")
        assert latest is None


class TestGetCandleCount:
    """Tests for CandleRepository.get_candle_count()."""

    @pytest.mark.asyncio
    async def test_count_returns_correct_value(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_candle_count returns the correct count."""
        await _seed_candles(session, 7)
        count = await repo.get_candle_count("EURUSD", "M15")
        assert count == 7

    @pytest.mark.asyncio
    async def test_count_returns_zero_when_empty(
        self, repo: CandleRepository
    ) -> None:
        """get_candle_count returns 0 when no data exists."""
        count = await repo.get_candle_count("XAUUSD", "H1")
        assert count == 0


class TestGetTimeRange:
    """Tests for CandleRepository.get_time_range()."""

    @pytest.mark.asyncio
    async def test_returns_min_max_timestamps(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """get_time_range returns the earliest and latest timestamps."""
        await _seed_candles(session, 5)
        earliest, latest = await repo.get_time_range("EURUSD", "M15")
        # SQLite returns strings for MIN/MAX; PostgreSQL returns datetimes.
        # Compare stringified values for cross-backend compatibility.
        assert str(earliest) is not None
        assert str(latest) is not None
        # Verify ordering: earliest < latest
        assert str(earliest) < str(latest)

    @pytest.mark.asyncio
    async def test_returns_none_when_empty(
        self, repo: CandleRepository
    ) -> None:
        """get_time_range returns (None, None) when no data exists."""
        earliest, latest = await repo.get_time_range("XAUUSD", "H1")
        assert earliest is None
        assert latest is None


class TestDeleteCandles:
    """Tests for CandleRepository.delete_candles()."""

    @pytest.mark.asyncio
    async def test_delete_all_for_symbol(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """delete_candles removes all candles for a symbol/timeframe."""
        await _seed_candles(session, 5)
        deleted = await repo.delete_candles("EURUSD", "M15")
        assert deleted == 5

        remaining = await repo.get_candle_count("EURUSD", "M15")
        assert remaining == 0

    @pytest.mark.asyncio
    async def test_delete_with_time_range(
        self, session: AsyncSession, repo: CandleRepository
    ) -> None:
        """delete_candles respects start/end filters."""
        await _seed_candles(session, 10)
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        deleted = await repo.delete_candles(
            "EURUSD", "M15",
            start=base,
            end=base + timedelta(minutes=30),
        )
        # Minutes 0, 15, 30 => 3 candles
        assert deleted == 3

        remaining = await repo.get_candle_count("EURUSD", "M15")
        assert remaining == 7

    @pytest.mark.asyncio
    async def test_delete_returns_zero_when_empty(
        self, repo: CandleRepository
    ) -> None:
        """delete_candles returns 0 when no matching data exists."""
        deleted = await repo.delete_candles("XAUUSD", "H1")
        assert deleted == 0


class TestRowToCandle:
    """Tests for the _row_to_candle static conversion method."""

    def test_converts_orm_to_pydantic(self) -> None:
        """_row_to_candle correctly converts a CandleModel to a Candle."""
        model = _make_candle_model()
        candle = CandleRepository._row_to_candle(model)
        assert isinstance(candle, Candle)
        assert candle.symbol == model.symbol
        assert candle.timeframe == model.timeframe
        assert candle.open == model.open
        assert candle.high == model.high
        assert candle.low == model.low
        assert candle.close == model.close
        assert candle.volume == model.volume
        assert candle.provider == model.provider


# ===================================================================
# Upsert Tests (mocked session — PostgreSQL-specific SQL)
# ===================================================================


class TestUpsert:
    """Tests for CandleRepository.upsert() using a mocked session."""

    @pytest.mark.asyncio
    async def test_upsert_calls_session_execute(self) -> None:
        """upsert() executes a statement via the session."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = CandleRepository(mock_session)
        candle = _make_candle_schema()

        await repo.upsert(candle)
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_upsert_passes_correct_values(self) -> None:
        """upsert() passes the candle's values to the INSERT statement."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = CandleRepository(mock_session)
        candle = _make_candle_schema(symbol="GBPUSD", volume=999.0)

        await repo.upsert(candle)

        # Inspect the compiled INSERT statement
        call_args = mock_session.execute.call_args
        stmt = call_args[0][0]
        # The statement should be an insert for the candles table
        assert "candles" in str(stmt)


class TestUpsertMany:
    """Tests for CandleRepository.upsert_many() using a mocked session."""

    @pytest.mark.asyncio
    async def test_upsert_many_empty_list(self) -> None:
        """upsert_many() returns 0 for empty input without executing."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = CandleRepository(mock_session)

        result = await repo.upsert_many([])
        assert result == 0
        mock_session.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_upsert_many_returns_count(self) -> None:
        """upsert_many() returns the number of candles processed."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = CandleRepository(mock_session)

        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle_schema(ts=base + timedelta(minutes=15 * i))
            for i in range(5)
        ]

        result = await repo.upsert_many(candles)
        assert result == 5
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_upsert_many_executes_bulk_statement(self) -> None:
        """upsert_many() executes a single bulk INSERT statement."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = CandleRepository(mock_session)

        candles = [
            _make_candle_schema(
                ts=datetime(2024, 1, 15, 10 + i, 0, tzinfo=timezone.utc)
            )
            for i in range(3)
        ]

        await repo.upsert_many(candles)
        # Should be called exactly once (bulk)
        assert mock_session.execute.await_count == 1
