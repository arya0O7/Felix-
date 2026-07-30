"""Audit Domain Event Handlers.

Subscribes to domain events from ALL 10 Hermes X engines to log timeline events
and construct immutable audit records automatically.
"""

from __future__ import annotations

import logging

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.audit.service import AuditService

logger = logging.getLogger(__name__)


def register_audit_event_handlers(
    event_bus: EventBus, audit_service: AuditService
) -> None:
    """Subscribe event handlers for all-engine audit logging."""

    async def _on_any_event(event: Event) -> None:
        try:
            payload = event.payload or {}
            engine_map = {
                DomainEventType.NEW_CANDLE: "MarketData",
                DomainEventType.STRUCTURE_UPDATED: "Structure",
                DomainEventType.BOS_DETECTED: "SmartMoney",
                DomainEventType.MARKET_CONTEXT_UPDATED: "Context",
                DomainEventType.EVIDENCE_UPDATED: "Evidence",
                DomainEventType.SCENARIO_CREATED: "Scenario",
                DomainEventType.DECISION_CREATED: "Decision",
                DomainEventType.TRADE_CANDIDATE_CREATED: "Decision",
                DomainEventType.STRATEGY_CREATED: "Strategy",
                DomainEventType.DIGITAL_TWIN_COMPLETED: "DigitalTwin",
                DomainEventType.TRADE_APPROVED: "RiskCommittee",
                DomainEventType.TRADE_REJECTED: "RiskCommittee",
            }

            engine_name = engine_map.get(event.event_type, "System")
            timeline_event = audit_service.engine.record_timeline_event(
                engine=engine_name,
                event_type=str(event.event_type),
                duration_ms=10.0,
                input_references={"event_type": str(event.event_type)},
                output_references=payload,
            )
            await audit_service.repository.record_timeline_event(timeline_event)

            # Auto-compile audit record on key trade decision triggers
            if event.event_type in (
                DomainEventType.TRADE_APPROVED,
                DomainEventType.TRADE_CANDIDATE_CREATED,
                DomainEventType.DECISION_CREATED,
            ):
                decision_id = payload.get("decision_id") or payload.get("candidate_id") or payload.get("id", "dec-1")
                symbol = payload.get("symbol", "EURUSD")
                direction = payload.get("direction", "Bullish")

                await audit_service.create_audit_record(
                    decision_id=decision_id,
                    symbol=symbol,
                    direction=direction,
                )
        except Exception as err:
            logger.exception("Failed to process event in audit handler: %s", err)

    # Subscribe to key domain events across engines
    all_types = [
        DomainEventType.NEW_CANDLE,
        DomainEventType.STRUCTURE_UPDATED,
        DomainEventType.BOS_DETECTED,
        DomainEventType.SMART_MONEY_UPDATED,
        DomainEventType.MARKET_CONTEXT_UPDATED,
        DomainEventType.EVIDENCE_UPDATED,
        DomainEventType.SCENARIO_CREATED,
        DomainEventType.DECISION_CREATED,
        DomainEventType.TRADE_CANDIDATE_CREATED,
        DomainEventType.STRATEGY_CREATED,
        DomainEventType.DIGITAL_TWIN_COMPLETED,
        DomainEventType.TRADE_APPROVED,
        DomainEventType.TRADE_REJECTED,
    ]

    for et in all_types:
        event_bus.subscribe(et, _on_any_event)
