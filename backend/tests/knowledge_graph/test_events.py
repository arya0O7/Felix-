"""Tests for Knowledge Graph Event Handlers."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.events.bus import Event
from app.knowledge_graph.events import GraphEventHandler, register_knowledge_graph_event_handlers
from app.knowledge_graph.service import set_knowledge_graph_service


@pytest.fixture
def mock_gs():
    """Provide a mock KnowledgeGraphService."""
    svc = MagicMock()
    svc.upsert_node = AsyncMock()
    svc.create_relationship = AsyncMock()
    svc.get_node = AsyncMock(return_value=MagicMock(id="inst", node_type="instrument", domain="market_data"))
    svc.deactivate_node = AsyncMock()
    return svc


@pytest.fixture
def handler(mock_gs):
    """Provide a GraphEventHandler with mock service."""
    return GraphEventHandler(mock_gs)


def make_event(event_type: str, data: dict | None = None) -> Event:
    return Event(event_type=event_type, payload=data or {})


class TestMarketDataEvents:
    async def test_new_candle(self, handler: GraphEventHandler, mock_gs):
        event = make_event("market_data.new_candle", {
            "symbol": "EURUSD", "timeframe": "M15", "timestamp": "2024-01-15T10:00:00Z",
        })
        await handler._handle_new_candle(event)
        assert mock_gs.upsert_node.called
        assert mock_gs.create_relationship.called

    async def test_symbol_list_updated(self, handler: GraphEventHandler, mock_gs):
        event = make_event("market_data.symbol_list_updated", {
            "symbols": ["EURUSD", "XAUUSD"],
        })
        await handler._handle_symbol_list_updated(event)
        assert mock_gs.upsert_node.call_count >= 2


class TestMarketStructureEvents:
    async def test_structure_updated(self, handler: GraphEventHandler, mock_gs):
        event = make_event("structure.updated", {
            "symbol": "EURUSD", "trend": "Bullish", "confidence": 85,
        })
        await handler._handle_structure_updated(event)
        assert mock_gs.upsert_node.called

    async def test_bos_detected(self, handler: GraphEventHandler, mock_gs):
        event = make_event("structure.bos_detected", {
            "symbol": "EURUSD", "direction": "up", "price": 1.1050,
        })
        await handler._handle_bos_detected(event)
        assert mock_gs.upsert_node.called

    async def test_choch_detected(self, handler: GraphEventHandler, mock_gs):
        event = make_event("structure.choch_detected", {
            "symbol": "EURUSD", "direction": "down",
        })
        await handler._handle_choch_detected(event)
        assert mock_gs.upsert_node.called

    async def test_trend_changed(self, handler: GraphEventHandler, mock_gs):
        mock_gs.get_node = AsyncMock(return_value=MagicMock(
            id="instrument_eurusd", properties={}, label="EURUSD",
        ))
        event = make_event("structure.trend_changed", {
            "symbol": "EURUSD", "new_trend": "Bearish",
        })
        await handler._handle_trend_changed(event)
        assert mock_gs.upsert_node.called


class TestSmartMoneyEvents:
    async def test_order_block_created(self, handler: GraphEventHandler, mock_gs):
        event = make_event("smart_money.order_block_created", {
            "symbol": "EURUSD", "type": "bullish",
        })
        await handler._handle_order_block_created(event)
        assert mock_gs.upsert_node.called

    async def test_ob_invalidated(self, handler: GraphEventHandler, mock_gs):
        event = make_event("smart_money.order_block_invalidated", {
            "order_block_id": "ob_abc",
        })
        await handler._handle_ob_invalidated(event)
        assert mock_gs.deactivate_node.called

    async def test_fvg_created(self, handler: GraphEventHandler, mock_gs):
        event = make_event("smart_money.fvg_created", {
            "symbol": "EURUSD", "type": "bullish",
        })
        await handler._handle_fvg_created(event)
        assert mock_gs.upsert_node.called

    async def test_liquidity_sweep(self, handler: GraphEventHandler, mock_gs):
        event = make_event("smart_money.liquidity_sweep", {
            "symbol": "EURUSD", "direction": "up",
        })
        await handler._handle_liquidity_sweep(event)
        assert mock_gs.upsert_node.called


class TestDecisionEvents:
    async def test_decision_created(self, handler: GraphEventHandler, mock_gs):
        mock_gs.get_node = AsyncMock(side_effect=[
            MagicMock(id="instrument_xauusd"),  # instrument exists
            MagicMock(id="scenario_1"),  # scenario exists
        ])
        event = make_event("decision.created", {
            "symbol": "XAUUSD",
            "status": "ACTIVE",
            "opportunity_score": 75.0,
            "selected_scenario": "scenario_1",
        })
        await handler._handle_decision_created(event)
        assert mock_gs.upsert_node.called
        assert mock_gs.create_relationship.called

    async def test_trade_candidate(self, handler: GraphEventHandler, mock_gs):
        mock_gs.get_node = AsyncMock(return_value=MagicMock(id="decision_1"))
        event = make_event("trade_candidate.created", {
            "candidate_id": "tc_1", "direction": "buy", "decision_id": "decision_1",
        })
        await handler._handle_trade_candidate(event)
        assert mock_gs.upsert_node.called


class TestRiskEvents:
    async def test_trade_approved(self, handler: GraphEventHandler, mock_gs):
        mock_gs.get_node = AsyncMock(return_value=MagicMock(id="tc_1"))
        event = make_event("risk.trade_approved", {
            "approval_id": "ra_1", "trade_candidate_id": "tc_1",
        })
        await handler._handle_trade_approved(event)
        assert mock_gs.upsert_node.called

    async def test_trade_rejected(self, handler: GraphEventHandler, mock_gs):
        mock_gs.get_node = AsyncMock(return_value=MagicMock(id="tc_1"))
        event = make_event("risk.trade_rejected", {
            "approval_id": "ra_2", "trade_candidate_id": "tc_1",
        })
        await handler._handle_trade_rejected(event)
        assert mock_gs.upsert_node.called


class TestRegistration:
    async def test_register_handlers(self, mock_gs):
        """Should register all event handlers without error."""
        event_bus = MagicMock()
        event_bus.subscribe = MagicMock()
        register_knowledge_graph_event_handlers(event_bus, mock_gs)
        # Should have subscribed to ~32 event types
        assert event_bus.subscribe.call_count >= 30
