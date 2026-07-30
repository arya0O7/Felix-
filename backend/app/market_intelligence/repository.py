"""Market Intelligence Repository."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.market_intelligence import (
    BondYieldModel,
    CotReportModel,
    EconomicEventModel,
    IntelligenceSourceModel,
    IntelligenceValidationLogModel,
    MarketStatusModel,
    VolatilityIndexModel,
)

logger = logging.getLogger(__name__)


class MarketIntelligenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # --- Sources ---

    async def upsert_source(self, source_id: str, name: str, source_type: str,
                            config: dict | None = None) -> None:
        stmt = select(IntelligenceSourceModel).where(IntelligenceSourceModel.id == source_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()
        now = datetime.now(timezone.utc)
        if existing:
            existing.name = name
            existing.source_type = source_type
            if config is not None:
                existing.config_json = config
            existing.updated_at = now
        else:
            self.session.add(IntelligenceSourceModel(
                id=source_id, name=name, source_type=source_type,
                config_json=config or {},
                created_at=now, updated_at=now,
            ))
        await self.session.flush()

    async def get_source(self, source_id: str) -> dict | None:
        stmt = select(IntelligenceSourceModel).where(IntelligenceSourceModel.id == source_id)
        res = await self.session.execute(stmt)
        m = res.scalar_one_or_none()
        return self._source_to_dict(m) if m else None

    async def list_sources(self) -> list[dict]:
        stmt = select(IntelligenceSourceModel).order_by(IntelligenceSourceModel.name)
        res = await self.session.execute(stmt)
        return [self._source_to_dict(m) for m in res.scalars().all()]

    async def update_source_health(self, source_id: str, health: str, success: bool = True) -> None:
        stmt = select(IntelligenceSourceModel).where(IntelligenceSourceModel.id == source_id)
        res = await self.session.execute(stmt)
        m = res.scalar_one_or_none()
        if m:
            m.health_status = health
            m.last_fetch_at = datetime.now(timezone.utc)
            if success:
                m.last_success_at = datetime.now(timezone.utc)
                m.error_count = 0
            else:
                m.error_count = (m.error_count or 0) + 1
            m.updated_at = datetime.now(timezone.utc)
            await self.session.flush()

    # --- Economic Events ---

    async def upsert_economic_event(self, event_id: str, source_id: str, currency: str,
                                    event_name: str, event_time: datetime, impact_level: str,
                                    previous: str | None = None, forecast: str | None = None,
                                    actual: str | None = None, category: str = "economic",
                                    description: str = "", is_high_impact: bool = False,
                                    raw: dict | None = None) -> str:
        stmt = select(EconomicEventModel).where(EconomicEventModel.id == event_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()
        now = datetime.now(timezone.utc)
        if existing:
            existing.actual_value = actual
            existing.forecast_value = forecast
            existing.impact_level = impact_level
            existing.normalized_data = raw or {}
        else:
            self.session.add(EconomicEventModel(
                id=event_id, source_id=source_id, currency=currency,
                event_name=event_name, event_time=event_time,
                impact_level=impact_level, previous_value=previous,
                forecast_value=forecast, actual_value=actual,
                category=category, description=description,
                is_high_impact=is_high_impact, scheduled_at=now,
                source_raw=raw or {}, created_at=now,
            ))
        await self.session.flush()
        return event_id

    async def list_economic_events(self, limit: int = 100, offset: int = 0,
                                   currency: str | None = None,
                                   impact: str | None = None,
                                   from_date: datetime | None = None) -> list[dict]:
        stmt = select(EconomicEventModel).order_by(EconomicEventModel.event_time)
        if currency:
            stmt = stmt.where(EconomicEventModel.currency == currency.upper())
        if impact:
            stmt = stmt.where(EconomicEventModel.impact_level == impact)
        if from_date:
            stmt = stmt.where(EconomicEventModel.event_time >= from_date)
        stmt = stmt.limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        return [self._econ_to_dict(m) for m in res.scalars().all()]

    async def get_upcoming_high_impact(self, limit: int = 20) -> list[dict]:
        now = datetime.now(timezone.utc)
        stmt = select(EconomicEventModel).where(
            EconomicEventModel.event_time >= now,
            EconomicEventModel.is_high_impact.is_(True),
        ).order_by(EconomicEventModel.event_time).limit(limit)
        res = await self.session.execute(stmt)
        return [self._econ_to_dict(m) for m in res.scalars().all()]

    # --- Market Status ---

    async def upsert_market_status(self, status_id: str, source_id: str, exchange: str,
                                   symbol: str, status_date: str, is_open: bool,
                                   reason: str | None = None) -> None:
        stmt = select(MarketStatusModel).where(MarketStatusModel.id == status_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()
        if existing:
            existing.is_open = is_open
            existing.reason = reason
        else:
            self.session.add(MarketStatusModel(
                id=status_id, source_id=source_id, exchange=exchange,
                symbol=symbol, status_date=status_date, is_open=is_open,
                reason=reason,
            ))
        await self.session.flush()

    async def list_market_status(self, exchange: str | None = None) -> list[dict]:
        stmt = select(MarketStatusModel).order_by(MarketStatusModel.status_date.desc())
        if exchange:
            stmt = stmt.where(MarketStatusModel.exchange == exchange)
        res = await self.session.execute(stmt)
        return [self._status_to_dict(m) for m in res.scalars().all()]

    # --- Volatility Indices ---

    async def save_volatility_index(self, source_id: str, symbol: str, value: float,
                                    change_pct: float | None, timestamp: datetime) -> None:
        self.session.add(VolatilityIndexModel(
            source_id=source_id, symbol=symbol.upper(), value=value,
            change_pct=change_pct, timestamp=timestamp,
        ))
        await self.session.flush()

    async def list_volatility_indices(self, symbol: str | None = None,
                                      limit: int = 100) -> list[dict]:
        stmt = select(VolatilityIndexModel).order_by(VolatilityIndexModel.timestamp.desc())
        if symbol:
            stmt = stmt.where(VolatilityIndexModel.symbol == symbol.upper())
        stmt = stmt.limit(limit)
        res = await self.session.execute(stmt)
        return [self._vix_to_dict(m) for m in res.scalars().all()]

    # --- COT Reports ---

    async def upsert_cot_report(self, report_id: str, source_id: str, symbol: str,
                                report_date: str, long_pos: int, short_pos: int) -> None:
        stmt = select(CotReportModel).where(CotReportModel.id == report_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()
        net = long_pos - short_pos
        if existing:
            existing.long_positions = long_pos
            existing.short_positions = short_pos
            existing.net_positions = net
        else:
            self.session.add(CotReportModel(
                id=report_id, source_id=source_id, symbol=symbol.upper(),
                report_date=report_date, long_positions=long_pos,
                short_positions=short_pos, net_positions=net,
            ))
        await self.session.flush()

    # --- Validation Log ---

    async def log_validation(self, source_id: str, record_id: str, record_type: str,
                             status: str, errors: list[dict] | None = None,
                             warnings: list[dict] | None = None) -> None:
        self.session.add(IntelligenceValidationLogModel(
            source_id=source_id, record_id=record_id, record_type=record_type,
            status=status, errors=errors or [], warnings=warnings or [],
            validated_at=datetime.now(timezone.utc),
        ))
        await self.session.flush()

    # --- Count helpers ---

    async def count_economic_events(self) -> int:
        stmt = select(func.count()).select_from(EconomicEventModel)
        res = await self.session.execute(stmt)
        return res.scalar_one()

    async def count_active_sources(self) -> int:
        stmt = select(func.count()).select_from(IntelligenceSourceModel).where(
            IntelligenceSourceModel.is_active.is_(True)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    # --- Dict helpers ---

    def _source_to_dict(self, m: IntelligenceSourceModel) -> dict:
        return {
            "id": m.id, "name": m.name, "source_type": m.source_type,
            "is_active": m.is_active, "config": m.config_json,
            "health_status": m.health_status,
            "last_fetch_at": m.last_fetch_at.isoformat() if m.last_fetch_at else None,
            "error_count": m.error_count,
        }

    def _econ_to_dict(self, m: EconomicEventModel) -> dict:
        return {
            "id": m.id, "source_id": m.source_id, "currency": m.currency,
            "event_name": m.event_name, "event_time": m.event_time.isoformat(),
            "impact_level": m.impact_level,
            "previous_value": m.previous_value, "forecast_value": m.forecast_value,
            "actual_value": m.actual_value, "category": m.category,
            "description": m.description, "is_high_impact": m.is_high_impact,
            "validation_status": m.validation_status,
        }

    def _status_to_dict(self, m: MarketStatusModel) -> dict:
        return {
            "id": m.id, "source_id": m.source_id, "exchange": m.exchange,
            "symbol": m.symbol, "status_date": m.status_date,
            "is_open": m.is_open, "reason": m.reason,
            "open_time": m.open_time, "close_time": m.close_time,
            "is_holiday": m.is_holiday,
        }

    def _vix_to_dict(self, m: VolatilityIndexModel) -> dict:
        return {
            "id": m.id, "source_id": m.source_id, "symbol": m.symbol,
            "value": m.value, "change_pct": m.change_pct,
            "timestamp": m.timestamp.isoformat(),
        }
