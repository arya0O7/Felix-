"""Tests for Market Intelligence Connectors."""

import pytest

from app.market_intelligence.connectors.economic_calendar import (
    EconomicCalendarConnector,
)


@pytest.fixture
def connector():
    return EconomicCalendarConnector(source_id="test_econ", name="Test Economic Calendar")


class TestEconomicCalendarConnector:
    async def test_fetch_returns_records(self, connector):
        records = await connector.fetch()
        assert len(records) > 0
        assert all("type" in r for r in records)

    async def test_fetch_contains_economic_events(self, connector):
        records = await connector.fetch()
        events = [r for r in records if r.get("type") == "economic_event"]
        assert len(events) > 0
        assert all("currency" in e for e in events)
        assert all("event_name" in e for e in events)

    async def test_source_type(self, connector):
        assert connector.get_source_type() == "economic_calendar"

    async def test_health_check(self, connector):
        health = await connector.health_check()
        assert health in ("healthy", "degraded", "down")

    async def test_record_error(self, connector):
        initial = connector._error_count
        connector.record_error()
        assert connector._error_count == initial + 1

    async def test_record_success(self, connector):
        connector.record_error()
        connector.record_success()
        assert connector._error_count == 0
        assert connector._last_fetch is not None
