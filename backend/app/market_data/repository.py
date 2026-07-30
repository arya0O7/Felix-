"""Candle Repository — data access layer for candle storage in PostgreSQL.

Architectural decision: The repository abstracts all database operations
for candle data. It uses async SQLAlchemy for non-blocking I/O and provides
both raw SQL for bulk operations and ORM queries for single-record access.

The repository owns the bidirectional conversion between ORM models and
Pydantic schemas. This ensures:
  1. ORM models never leak into the service or API layers
  2. Pydantic schemas are always the public contract
  3. Database schema changes are isolated to this module
"""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.market_data.schemas import Candle
from app.models.candle import CandleModel

logger = logging.getLogger(__name__)


class CandleRepository:
    """Data access layer for candle operations.

    Usage:
        repo = CandleRepository(session)
        await repo.upsert_many(candles)
        candles = await repo.get_candles("EURUSD", "M15", start, end)
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, candle: Candle) -> None:
        """Insert or update a single candle.

        Uses PostgreSQL's ON CONFLICT to handle duplicates gracefully.
        If a candle with the same (symbol, timeframe, timestamp) exists,
        its OHLCV values are updated.
        """
        stmt = pg_insert(CandleModel).values(
            symbol=candle.symbol,
            timeframe=candle.timeframe,
            timestamp=candle.timestamp,
            open=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            provider=candle.provider,
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_candle_symbol_tf_ts",
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "provider": stmt.excluded.provider,
            },
        )
        await self._session.execute(stmt)

    async def upsert_many(self, candles: list[Candle]) -> int:
        """Bulk upsert candles using PostgreSQL's INSERT ... ON CONFLICT.

        Returns:
            Number of candles processed.
        """
        if not candles:
            return 0

        values = [
            {
                "symbol": c.symbol,
                "timeframe": c.timeframe,
                "timestamp": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "provider": c.provider,
            }
            for c in candles
        ]

        stmt = pg_insert(CandleModel).values(values)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_candle_symbol_tf_ts",
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "provider": stmt.excluded.provider,
            },
        )
        await self._session.execute(stmt)
        return len(values)

    async def get_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 1000,
        order: str = "desc",
    ) -> list[Candle]:
        """Query candles by symbol and timeframe with optional time range.

        Args:
            symbol: Trading symbol.
            timeframe: Candle timeframe.
            start: Start of time range (inclusive). None = no lower bound.
            end: End of time range (inclusive). None = no upper bound.
            limit: Maximum number of candles to return.
            order: "asc" for oldest first, "desc" for newest first.

        Returns:
            List of Candle objects.
        """
        if not self._session:
            return []
        try:
            stmt = select(CandleModel).where(
                CandleModel.symbol == symbol,
                CandleModel.timeframe == timeframe,
            )

            if start is not None:
                stmt = stmt.where(CandleModel.timestamp >= start)
            if end is not None:
                stmt = stmt.where(CandleModel.timestamp <= end)

            if order == "desc":
                stmt = stmt.order_by(CandleModel.timestamp.desc())
            else:
                stmt = stmt.order_by(CandleModel.timestamp.asc())

            stmt = stmt.limit(limit)

            result = await self._session.execute(stmt)
            rows = result.scalars().all()
            return [self._row_to_candle(row) for row in rows]
        except Exception as e:
            logger.debug("CandleRepository DB query fallback: %s", e)
            return []

    async def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        """Get the most recent candle for a symbol/timeframe."""
        if not self._session:
            return None
        try:
            stmt = (
                select(CandleModel)
                .where(
                    CandleModel.symbol == symbol,
                    CandleModel.timeframe == timeframe,
                )
                .order_by(CandleModel.timestamp.desc())
                .limit(1)
            )
            result = await self._session.execute(stmt)
            row = result.scalar_one_or_none()
            return self._row_to_candle(row) if row else None
        except Exception:
            return None

    async def get_candle_count(
        self, symbol: str, timeframe: str
    ) -> int:
        """Count total candles for a symbol/timeframe."""
        if not self._session:
            return 0
        try:
            stmt = text(
                "SELECT COUNT(*) FROM candles "
                "WHERE symbol = :symbol AND timeframe = :timeframe"
            )
            result = await self._session.execute(
                stmt, {"symbol": symbol, "timeframe": timeframe}
            )
            return result.scalar_one()
        except Exception:
            return 0

    async def get_time_range(
        self, symbol: str, timeframe: str
    ) -> tuple[datetime | None, datetime | None]:
        """Get the earliest and latest candle timestamps for a symbol."""
        if not self._session:
            return (None, None)
        try:
            stmt = text(
                "SELECT MIN(timestamp), MAX(timestamp) FROM candles "
                "WHERE symbol = :symbol AND timeframe = :timeframe"
            )
            result = await self._session.execute(
                stmt, {"symbol": symbol, "timeframe": timeframe}
            )
            row = result.one()
            return (row[0], row[1])
        except Exception:
            return (None, None)

    async def delete_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> int:
        """Delete candles matching the criteria.

        Returns:
            Number of candles deleted.
        """
        from sqlalchemy import delete

        stmt = delete(CandleModel).where(
            CandleModel.symbol == symbol,
            CandleModel.timeframe == timeframe,
        )

        if start is not None:
            stmt = stmt.where(CandleModel.timestamp >= start)
        if end is not None:
            stmt = stmt.where(CandleModel.timestamp <= end)

        result = await self._session.execute(stmt)
        return result.rowcount

    @staticmethod
    def _row_to_candle(row: CandleModel) -> Candle:
        """Convert an ORM CandleModel to a Pydantic Candle schema."""
        return Candle(
            symbol=row.symbol,
            timeframe=row.timeframe,
            timestamp=row.timestamp,
            open=row.open,
            high=row.high,
            low=row.low,
            close=row.close,
            volume=row.volume,
            provider=row.provider,
        )
