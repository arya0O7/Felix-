"""Smart Money Repository — Data Access Layer.

Handles database persistence and historical queries for liquidity levels, Order Blocks,
Fair Value Gaps, Supply/Demand zones, Breaker Blocks, and Smart Money snapshots.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.smart_money import (
    FairValueGapModel,
    OrderBlockModel,
    SmartMoneySnapshotModel,
)
from app.shared.contracts.smart_money import (
    FairValueGap,
    OrderBlock,
    SmartMoneyResponse,
)

logger = logging.getLogger(__name__)


class SmartMoneyRepository:
    """Data access layer for Smart Money Engine persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_order_blocks(self, order_blocks: list[OrderBlock]) -> int:
        """Save a list of Order Blocks."""
        if not order_blocks:
            return 0
        saved = 0
        for ob in order_blocks:
            stmt = select(OrderBlockModel).where(OrderBlockModel.id == ob.id)
            res = await self._session.execute(stmt)
            existing = res.scalar_one_or_none()
            if existing is None:
                model = OrderBlockModel(
                    id=ob.id,
                    symbol=ob.symbol,
                    timeframe=ob.timeframe,
                    type=ob.type,
                    price_top=ob.price_top,
                    price_bottom=ob.price_bottom,
                    creation_timestamp=ob.creation_timestamp,
                    freshness=ob.freshness,
                    touch_count=ob.touch_count,
                    score=ob.score,
                )
                self._session.add(model)
                saved += 1
            else:
                existing.freshness = ob.freshness
                existing.touch_count = ob.touch_count
                existing.score = ob.score
        await self._session.flush()
        return saved

    async def get_order_blocks(
        self, symbol: str, timeframe: str, limit: int = 50
    ) -> list[OrderBlock]:
        """Fetch historical active Order Blocks."""
        stmt = (
            select(OrderBlockModel)
            .where(
                OrderBlockModel.symbol == symbol,
                OrderBlockModel.timeframe == timeframe,
            )
            .order_by(OrderBlockModel.creation_timestamp.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        rows = result.scalars().all()
        return [
            OrderBlock(
                id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                type=r.type,  # type: ignore[arg-type]
                price_top=r.price_top,
                price_bottom=r.price_bottom,
                creation_timestamp=r.creation_timestamp,
                freshness=r.freshness,  # type: ignore[arg-type]
                touch_count=r.touch_count,
                score=r.score,
            )
            for r in rows
        ]

    async def save_fvgs(self, fvgs: list[FairValueGap]) -> int:
        """Save a list of Fair Value Gaps."""
        if not fvgs:
            return 0
        saved = 0
        for fvg in fvgs:
            stmt = select(FairValueGapModel).where(FairValueGapModel.id == fvg.id)
            res = await self._session.execute(stmt)
            existing = res.scalar_one_or_none()
            if existing is None:
                model = FairValueGapModel(
                    id=fvg.id,
                    symbol=fvg.symbol,
                    timeframe=fvg.timeframe,
                    type=fvg.type,
                    top_price=fvg.top_price,
                    bottom_price=fvg.bottom_price,
                    gap_size=fvg.gap_size,
                    creation_timestamp=fvg.creation_timestamp,
                    status=fvg.status,
                    fill_percentage=fvg.fill_percentage,
                )
                self._session.add(model)
                saved += 1
            else:
                existing.status = fvg.status
                existing.fill_percentage = fvg.fill_percentage
        await self._session.flush()
        return saved

    async def get_fvgs(
        self, symbol: str, timeframe: str, limit: int = 50
    ) -> list[FairValueGap]:
        """Fetch historical Fair Value Gaps."""
        stmt = (
            select(FairValueGapModel)
            .where(
                FairValueGapModel.symbol == symbol,
                FairValueGapModel.timeframe == timeframe,
            )
            .order_by(FairValueGapModel.creation_timestamp.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        rows = result.scalars().all()
        return [
            FairValueGap(
                id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                type=r.type,  # type: ignore[arg-type]
                top_price=r.top_price,
                bottom_price=r.bottom_price,
                gap_size=r.gap_size,
                creation_timestamp=r.creation_timestamp,
                status=r.status,  # type: ignore[arg-type]
                fill_percentage=r.fill_percentage,
            )
            for r in rows
        ]

    async def save_snapshot(self, response: SmartMoneyResponse) -> None:
        """Save a Smart Money analysis snapshot."""
        model = SmartMoneySnapshotModel(
            symbol=response.symbol,
            timeframe=response.timeframe,
            premium_zone=response.premium_discount.zone,
            premium_pct=response.premium_discount.percentage,
            efficiency_score=response.market_efficiency.score,
            efficiency_state=response.market_efficiency.state,
            timestamp=response.timestamp,
        )
        self._session.add(model)
        await self._session.flush()

    async def get_latest_snapshot(
        self, symbol: str, timeframe: str
    ) -> SmartMoneySnapshotModel | None:
        """Fetch latest Smart Money snapshot model."""
        stmt = (
            select(SmartMoneySnapshotModel)
            .where(
                SmartMoneySnapshotModel.symbol == symbol,
                SmartMoneySnapshotModel.timeframe == timeframe,
            )
            .order_by(SmartMoneySnapshotModel.timestamp.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
