"""Evidence Repository — Persistence & Query Access Layer.

Handles storage and retrieval of evidence items, timeline logs, composite snapshots,
and category weight configurations.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.evidence import (
    CompositeEvidenceSnapshotModel,
    EvidenceItemModel,
    EvidenceTimelineModel,
)
from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceItem,
)

logger = logging.getLogger(__name__)


class EvidenceRepository:
    """Async database repository for Evidence data."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_evidence_items(self, items: list[EvidenceItem]) -> int:
        """Persist or update evidence item models."""
        count = 0
        for item in items:
            stmt = select(EvidenceItemModel).where(EvidenceItemModel.id == item.id)
            res = await self.session.execute(stmt)
            existing = res.scalar_one_or_none()

            if existing:
                existing.strength = item.strength
                existing.confidence = item.confidence
                existing.weight = item.weight
                existing.active = item.active
            else:
                model = EvidenceItemModel(
                    id=item.id,
                    symbol="XAUUSD",  # fallback symbol default
                    timeframe=item.timeframe,
                    category=item.category,
                    name=item.name,
                    direction=item.direction,
                    strength=item.strength,
                    confidence=item.confidence,
                    weight=item.weight,
                    reason=item.reason,
                    active=item.active,
                    timestamp=item.timestamp,
                )
                self.session.add(model)
            count += 1

        await self.session.commit()
        return count

    async def save_composite_snapshot(
        self, snapshot: CompositeEvidenceSnapshot
    ) -> None:
        """Persist composite snapshot model."""
        model = CompositeEvidenceSnapshotModel(
            symbol=snapshot.symbol,
            timeframe=snapshot.timeframe,
            bullish_score=snapshot.bullish_score,
            bearish_score=snapshot.bearish_score,
            neutral_score=snapshot.neutral_score,
            active_evidence=snapshot.active_evidence,
            timestamp=snapshot.timestamp,
        )
        self.session.add(model)
        await self.session.commit()

    async def save_timeline_entry(
        self,
        evidence_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        reason: str,
        timestamp,
    ) -> None:
        """Persist timeline entry model."""
        model = EvidenceTimelineModel(
            evidence_id=evidence_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            reason=reason,
            timestamp=timestamp,
        )
        self.session.add(model)
        await self.session.commit()

    async def get_active_evidence(
        self, symbol: str, timeframe: str
    ) -> list[EvidenceItem]:
        """Fetch active evidence items."""
        if not self.session:
            return []
        try:
            stmt = (
                select(EvidenceItemModel)
                .where(
                    EvidenceItemModel.symbol == symbol,
                    EvidenceItemModel.timeframe == timeframe,
                    EvidenceItemModel.active.is_(True),
                )
                .order_by(EvidenceItemModel.timestamp.desc())
            )
            res = await self.session.execute(stmt)
            rows = res.scalars().all()
            return [
                EvidenceItem(
                    id=r.id,
                    category=r.category,  # type: ignore[arg-type]
                    name=r.name,
                    direction=r.direction,  # type: ignore[arg-type]
                    strength=r.strength,
                    confidence=r.confidence,
                    weight=r.weight,
                    reason=r.reason,
                    timeframe=r.timeframe,
                    active=r.active,
                    timestamp=r.timestamp,
                )
                for r in rows
            ]
        except Exception:
            return []

    async def get_latest_composite(
        self, symbol: str, timeframe: str
    ) -> CompositeEvidenceSnapshot | None:
        """Fetch latest composite evidence snapshot."""
        if not self.session:
            return None
        try:
            stmt = (
                select(CompositeEvidenceSnapshotModel)
                .where(
                    CompositeEvidenceSnapshotModel.symbol == symbol,
                    CompositeEvidenceSnapshotModel.timeframe == timeframe,
                )
                .order_by(CompositeEvidenceSnapshotModel.timestamp.desc())
                .limit(1)
            )
            res = await self.session.execute(stmt)
            row = res.scalar_one_or_none()
            if not row:
                return None

            active_items = await self.get_active_evidence(symbol, timeframe)

            return CompositeEvidenceSnapshot(
                symbol=row.symbol,
                timeframe=row.timeframe,
                bullish_score=row.bullish_score,
                bearish_score=row.bearish_score,
                neutral_score=row.neutral_score,
                active_evidence=row.active_evidence,
                top_evidence=active_items[:5],
                timestamp=row.timestamp,
            )
        except Exception:
            return None
