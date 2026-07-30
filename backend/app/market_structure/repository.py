"""Market Structure Repository — Data Access Layer.

Handles persistence and querying for swings, BOS events, CHoCH events,
and structure analysis snapshots using SQLAlchemy async sessions.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.market_structure import (
    BOSModel,
    CHoCHModel,
    StructureSnapshotModel,
    SwingModel,
)
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
    SwingPoint,
)

logger = logging.getLogger(__name__)


class MarketStructureRepository:
    """Data access layer for Market Structure state and historical records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_swings(self, swings: list[SwingPoint]) -> int:
        """Save a list of SwingPoints to the database."""
        if not swings:
            return 0

        saved = 0
        for s in swings:
            # Check if swing already exists
            stmt = select(SwingModel).where(SwingModel.id == s.id)
            result = await self._session.execute(stmt)
            if result.scalar_one_or_none() is None:
                model = SwingModel(
                    id=s.id,
                    symbol=s.symbol,
                    timeframe=s.timeframe,
                    swing_type=s.swing_type,
                    level=s.level,
                    price=s.price,
                    timestamp=s.timestamp,
                    index_val=s.index,
                )
                self._session.add(model)
                saved += 1
        await self._session.flush()
        return saved

    async def get_swings(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
    ) -> list[SwingPoint]:
        """Fetch historical swings for a symbol and timeframe."""
        stmt = (
            select(SwingModel)
            .where(
                SwingModel.symbol == symbol,
                SwingModel.timeframe == timeframe,
            )
            .order_by(SwingModel.timestamp.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        rows = result.scalars().all()
        # Convert back to SwingPoint models in ascending timestamp order
        swings = [
            SwingPoint(
                id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                swing_type=r.swing_type,  # type: ignore[arg-type]
                level=r.level,  # type: ignore[arg-type]
                price=r.price,
                timestamp=r.timestamp,
                index=r.index_val,
            )
            for r in rows
        ]
        return sorted(swings, key=lambda s: s.timestamp)

    async def save_bos(self, symbol: str, timeframe: str, bos: BOSResult) -> None:
        """Save a Break of Structure event."""
        if not bos.detected or bos.price is None or bos.timestamp is None:
            return

        model = BOSModel(
            symbol=symbol,
            timeframe=timeframe,
            direction=bos.direction or "Bullish",
            price=bos.price,
            timestamp=bos.timestamp,
            broken_swing_id=bos.broken_swing_id,
        )
        self._session.add(model)
        await self._session.flush()

    async def save_choch(self, symbol: str, timeframe: str, choch: CHoCHResult) -> None:
        """Save a Change of Character event."""
        if not choch.detected or choch.confirmation_timestamp is None:
            return

        model = CHoCHModel(
            symbol=symbol,
            timeframe=timeframe,
            direction=choch.direction or "Bullish",
            previous_trend=choch.previous_trend or "Neutral",
            new_trend=choch.new_trend or "Bullish",
            confirmation_timestamp=choch.confirmation_timestamp,
            broken_swing_id=choch.broken_swing_id,
        )
        self._session.add(model)
        await self._session.flush()

    async def save_snapshot(self, analysis: StructureAnalysis) -> None:
        """Save a market structure analysis snapshot."""
        model = StructureSnapshotModel(
            symbol=analysis.symbol,
            timeframe=analysis.timeframe,
            trend=analysis.trend,
            confidence=analysis.confidence,
            hh=analysis.major_structure.hh,
            hl=analysis.major_structure.hl,
            lh=analysis.major_structure.lh,
            ll=analysis.major_structure.ll,
            bos_detected=analysis.bos.detected,
            bos_direction=analysis.bos.direction,
            bos_price=analysis.bos.price,
            choch_detected=analysis.choch.detected,
            latest_swing_high=analysis.latest_swing_high,
            latest_swing_low=analysis.latest_swing_low,
            timestamp=analysis.timestamp,
        )
        self._session.add(model)
        await self._session.flush()

    async def get_latest_snapshot(
        self, symbol: str, timeframe: str
    ) -> StructureAnalysis | None:
        """Fetch the most recent structure analysis snapshot."""
        stmt = (
            select(StructureSnapshotModel)
            .where(
                StructureSnapshotModel.symbol == symbol,
                StructureSnapshotModel.timeframe == timeframe,
            )
            .order_by(StructureSnapshotModel.timestamp.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return self._row_to_analysis(row)

    async def get_snapshot_history(
        self, symbol: str, timeframe: str, limit: int = 100
    ) -> list[StructureAnalysis]:
        """Fetch historical structure snapshots."""
        stmt = (
            select(StructureSnapshotModel)
            .where(
                StructureSnapshotModel.symbol == symbol,
                StructureSnapshotModel.timeframe == timeframe,
            )
            .order_by(StructureSnapshotModel.timestamp.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        rows = result.scalars().all()
        return [self._row_to_analysis(r) for r in rows]

    @staticmethod
    def _row_to_analysis(row: StructureSnapshotModel) -> StructureAnalysis:
        return StructureAnalysis(
            symbol=row.symbol,
            timeframe=row.timeframe,
            trend=row.trend,  # type: ignore[arg-type]
            confidence=row.confidence,
            major_structure=MajorStructureFlags(
                hh=row.hh, hl=row.hl, lh=row.lh, ll=row.ll
            ),
            bos=BOSResult(
                detected=row.bos_detected,
                direction=row.bos_direction,  # type: ignore[arg-type]
                price=row.bos_price,
                timestamp=row.timestamp if row.bos_detected else None,
            ),
            choch=CHoCHResult(
                detected=row.choch_detected,
            ),
            latest_swing_high=row.latest_swing_high,
            latest_swing_low=row.latest_swing_low,
            timestamp=row.timestamp,
        )
