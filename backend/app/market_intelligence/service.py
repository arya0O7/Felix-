"""Market Intelligence Service — Orchestration Layer."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.market_intelligence.connectors.base import BaseIntelligenceConnector
from app.market_intelligence.events import MarketIntelligenceEventPublisher
from app.market_intelligence.normalizer import NormalizationEngine
from app.market_intelligence.repository import MarketIntelligenceRepository
from app.market_intelligence.validation import ValidationEngine

logger = logging.getLogger(__name__)


class MarketIntelligenceService:
    def __init__(self, event_bus: Any, session_factory: Any) -> None:
        self._session_factory = session_factory
        self._publisher = MarketIntelligenceEventPublisher(event_bus)
        self._normalizer = NormalizationEngine()
        self._validator = ValidationEngine()
        self._connectors: dict[str, BaseIntelligenceConnector] = {}

    async def register_connector(self, connector: BaseIntelligenceConnector) -> None:
        self._connectors[connector.source_id] = connector
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            await repo.upsert_source(
                source_id=connector.source_id,
                name=connector.name,
                source_type=connector.get_source_type(),
                config=getattr(connector, "config", {}),
            )
            await session.commit()
        finally:
            await session.close()
        logger.info("Registered connector: %s (%s)", connector.name, connector.source_id)

    async def fetch_source(self, source_id: str) -> int:
        connector = self._connectors.get(source_id)
        if not connector:
            raise ValueError(f"Unknown connector: {source_id}")

        records = await connector.fetch()
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            count = 0
            for record in records:
                validation = await self._validator.validate(record, source_id)
                await repo.log_validation(
                    source_id=source_id,
                    record_id=record.get("id", str(uuid4())),
                    record_type=validation["record_type"],
                    status=validation["status"],
                    errors=validation["errors"],
                    warnings=validation["warnings"],
                )
                if validation["status"] == "rejected":
                    continue

                normalized = self._normalizer.normalize(record)
                await self._persist_normalized(repo, normalized, source_id)
                count += 1

            if count > 0:
                connector.record_success()
                await repo.update_source_health(source_id, "healthy", success=True)
            else:
                await repo.update_source_health(source_id, "degraded", success=False)

            await session.commit()
            return count
        except Exception as e:
            await repo.update_source_health(source_id, "down", success=False)
            connector.record_error()
            await session.commit()
            logger.error("Fetch failed for %s: %s", source_id, e)
            raise
        finally:
            await session.close()

    async def fetch_all(self) -> dict[str, int]:
        results = {}
        for sid in self._connectors:
            try:
                results[sid] = await self.fetch_source(sid)
            except Exception as e:
                results[sid] = -1
                logger.warning("Fetch %s failed: %s", sid, e)
        return results

    async def _persist_normalized(self, repo: MarketIntelligenceRepository,
                                  record: dict, source_id: str) -> None:
        record_type = record.get("type", "unknown")
        if record_type == "economic_event":
            await repo.upsert_economic_event(
                event_id=record.get("id", str(uuid4())),
                source_id=source_id,
                currency=record.get("currency", "USD"),
                event_name=record.get("event_name", ""),
                event_time=datetime.fromisoformat(
                    record.get("event_time", datetime.now(timezone.utc).isoformat())
                ),
                impact_level=record.get("impact_level", "medium"),
                previous=record.get("previous_value"),
                forecast=record.get("forecast_value"),
                actual=record.get("actual_value"),
                category=record.get("category", "economic"),
                description=record.get("description", ""),
                is_high_impact=record.get("is_high_impact", False),
                raw=record,
            )
        elif record_type == "market_status":
            await repo.upsert_market_status(
                status_id=record.get("id", str(uuid4())),
                source_id=source_id,
                exchange=record.get("exchange", ""),
                symbol=record.get("symbol", ""),
                status_date=record.get("status_date", ""),
                is_open=record.get("is_open", True),
                reason=record.get("reason"),
            )
        elif record_type == "volatility":
            ts_str = record.get("timestamp", datetime.now(timezone.utc).isoformat())
            await repo.save_volatility_index(
                source_id=source_id,
                symbol=record.get("symbol", ""),
                value=record.get("value", 0),
                change_pct=record.get("change_pct"),
                timestamp=datetime.fromisoformat(ts_str.replace("Z", "+00:00")),
            )
        elif record_type == "cot":
            await repo.upsert_cot_report(
                report_id=record.get("id", str(uuid4())),
                source_id=source_id,
                symbol=record.get("symbol", ""),
                report_date=record.get("report_date", ""),
                long_pos=record.get("long_positions", 0),
                short_pos=record.get("short_positions", 0),
            )
        elif record_type == "bond_yield":
            pass  # persists through normalizers

    # --- Query methods ---

    async def get_economic_events(self, **kwargs) -> list[dict]:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            return await repo.list_economic_events(**kwargs)
        finally:
            await session.close()

    async def get_upcoming_high_impact(self, limit: int = 20) -> list[dict]:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            return await repo.get_upcoming_high_impact(limit)
        finally:
            await session.close()

    async def get_market_status(self, exchange: str | None = None) -> list[dict]:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            return await repo.list_market_status(exchange=exchange)
        finally:
            await session.close()

    async def get_sources(self) -> list[dict]:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            return await repo.list_sources()
        finally:
            await session.close()

    async def get_health(self) -> list[dict]:
        sources = await self.get_sources()
        return [
            {"id": s["id"], "name": s["name"], "source_type": s["source_type"],
             "is_active": s["is_active"], "health_status": s["health_status"],
             "last_fetch_at": s["last_fetch_at"], "error_count": s["error_count"]}
            for s in sources
        ]

    async def get_volatility(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            return await repo.list_volatility_indices(symbol=symbol, limit=limit)
        finally:
            await session.close()

    async def get_stats(self) -> dict:
        session: AsyncSession = self._session_factory()
        try:
            repo = MarketIntelligenceRepository(session)
            events_count = await repo.count_economic_events()
            sources_count = await repo.count_active_sources()
            return {
                "economic_events": events_count,
                "active_sources": sources_count,
                "connectors": len(self._connectors),
            }
        finally:
            await session.close()
