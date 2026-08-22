"""Market Context Repository — Persistence & Query Access Layer.

Handles storage and retrieval of regime history, session history, volatility metrics,
and Market Context snapshot records.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.market_context import (
    MarketContextSnapshotModel,
    RegimeHistoryModel,
    SessionHistoryModel,
    VolatilityMetricsModel,
)
from app.shared.contracts.context import (
    ContextEfficiency,
    MarketContextResponse,
    MarketContextSummary,
    ParticipationMetrics,
    RegimeClassification,
    SessionAnalysis,
    TrendQuality,
    VolatilityMetrics,
)

logger = logging.getLogger(__name__)


class MarketContextRepository:
    """Async database repository for Market Context data."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_snapshot(self, response: MarketContextResponse) -> None:
        """Persist Market Context snapshot, regime, session, and volatility models."""
        ctx = response.market_context

        snapshot_model = MarketContextSnapshotModel(
            symbol=response.symbol,
            timeframe=response.timeframe,
            regime=ctx.regime,
            confidence=ctx.confidence,
            session=ctx.session,
            volatility=ctx.volatility,
            trend_quality=ctx.trend_quality,
            efficiency=ctx.efficiency,
            participation=ctx.participation,
            overall_score=ctx.overall_score,
            timestamp=response.timestamp,
        )
        self.session.add(snapshot_model)

        regime_model = RegimeHistoryModel(
            symbol=response.symbol,
            timeframe=response.timeframe,
            regime=response.regime_detail.regime,
            confidence=response.regime_detail.confidence,
            timestamp=response.timestamp,
        )
        self.session.add(regime_model)

        session_model = SessionHistoryModel(
            symbol=response.symbol,
            timeframe=response.timeframe,
            session=response.session_detail.session,
            expected_liquidity=response.session_detail.expected_liquidity,
            is_overlap=response.session_detail.is_overlap,
            timestamp=response.timestamp,
        )
        self.session.add(session_model)

        vol_model = VolatilityMetricsModel(
            symbol=response.symbol,
            timeframe=response.timeframe,
            score=response.volatility_detail.score,
            regime=response.volatility_detail.regime,
            atr_percentile=response.volatility_detail.atr_percentile,
            is_expanding=response.volatility_detail.is_expanding,
            timestamp=response.timestamp,
        )
        self.session.add(vol_model)

        await self.session.commit()

    async def get_latest_snapshot(
        self, symbol: str, timeframe: str
    ) -> MarketContextResponse | None:
        """Fetch latest Market Context snapshot."""
        stmt = (
            select(MarketContextSnapshotModel)
            .where(
                MarketContextSnapshotModel.symbol == symbol,
                MarketContextSnapshotModel.timeframe == timeframe,
            )
            .order_by(MarketContextSnapshotModel.timestamp.desc())
            .limit(1)
        )
        res = await self.session.execute(stmt)
        row = res.scalar_one_or_none()
        if not row:
            return None

        summary = MarketContextSummary(
            regime=row.regime,
            confidence=row.confidence,
            session=row.session,
            volatility=row.volatility,
            trend_quality=row.trend_quality,
            efficiency=row.efficiency,
            participation=row.participation,
            overall_score=row.overall_score,
        )

        return MarketContextResponse(
            symbol=row.symbol,
            timeframe=row.timeframe,
            market_context=summary,
            regime_detail=RegimeClassification(
                regime=row.regime,  # type: ignore[arg-type]
                confidence=row.confidence,
                evidence=[],
            ),
            session_detail=SessionAnalysis(
                session=row.session,  # type: ignore[arg-type]
                utc_time=row.timestamp.strftime("%H:%M UTC"),
                expected_liquidity="High",
                is_overlap=False,
            ),
            volatility_detail=VolatilityMetrics(
                score=50,
                regime=row.volatility,  # type: ignore[arg-type]
                atr_percentile=50.0,
                is_expanding=False,
            ),
            trend_quality_detail=TrendQuality(
                score=row.trend_quality,
                cleanliness="Good",
                momentum_persistence=75.0,
                explanation="Historical persisted snapshot",
            ),
            efficiency_detail=ContextEfficiency(
                state="Efficient",
                wick_body_ratio=1.0,
                gap_frequency=0.0,
                delivery_score=row.efficiency,
            ),
            participation_detail=ParticipationMetrics(
                score=row.participation,
                relative_volume=1.0,
                classification="Moderate",
            ),
            timestamp=row.timestamp,
        )

    async def get_context_history(
        self, symbol: str, timeframe: str, limit: int = 50
    ) -> Sequence[MarketContextSnapshotModel]:
        """Fetch historical snapshots."""
        stmt = (
            select(MarketContextSnapshotModel)
            .where(
                MarketContextSnapshotModel.symbol == symbol,
                MarketContextSnapshotModel.timeframe == timeframe,
            )
            .order_by(MarketContextSnapshotModel.timestamp.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def get_regime_history(
        self, symbol: str, timeframe: str = "M15", limit: int = 50
    ) -> Sequence[RegimeHistoryModel]:
        """Fetch regime history."""
        stmt = (
            select(RegimeHistoryModel)
            .where(
                RegimeHistoryModel.symbol == symbol,
                RegimeHistoryModel.timeframe == timeframe,
            )
            .order_by(RegimeHistoryModel.timestamp.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def get_session_history(
        self, symbol: str, timeframe: str = "M15", limit: int = 50
    ) -> Sequence[SessionHistoryModel]:
        """Fetch session history."""
        stmt = (
            select(SessionHistoryModel)
            .where(
                SessionHistoryModel.symbol == symbol,
                SessionHistoryModel.timeframe == timeframe,
            )
            .order_by(SessionHistoryModel.timestamp.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def get_volatility_metrics(
        self, symbol: str, timeframe: str = "M15", limit: int = 50
    ) -> Sequence[VolatilityMetricsModel]:
        """Fetch volatility metrics history."""
        stmt = (
            select(VolatilityMetricsModel)
            .where(
                VolatilityMetricsModel.symbol == symbol,
                VolatilityMetricsModel.timeframe == timeframe,
            )
            .order_by(VolatilityMetricsModel.timestamp.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()
