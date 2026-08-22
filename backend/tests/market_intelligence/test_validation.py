"""Tests for Market Intelligence Validation Engine."""

import pytest

from app.market_intelligence.validation import ValidationEngine


@pytest.fixture
def validator():
    return ValidationEngine()


class TestEconomicEventValidation:
    async def test_valid_economic_event(self, validator):
        v = await validator.validate({
            "type": "economic_event",
            "id": "e1",
            "currency": "USD",
            "event_name": "NFP",
            "impact_level": "high",
            "event_time": "2024-01-15T13:30:00+00:00",
        }, "source_1")
        assert v["status"] == "passed"

    async def test_missing_required_fields(self, validator):
        v = await validator.validate({"type": "economic_event", "id": "e2"}, "source_1")
        assert v["status"] == "rejected"
        assert len(v["errors"]) >= 3

    async def test_missing_type(self, validator):
        v = await validator.validate({"id": "e3", "currency": "USD"}, "source_1")
        assert v["status"] == "rejected"
        assert any(e["field"] == "type" for e in v["errors"])

    async def test_invalid_timestamp(self, validator):
        v = await validator.validate({
            "type": "economic_event", "id": "e4",
            "currency": "USD", "event_name": "CPI",
            "impact_level": "high", "event_time": "not-a-date",
        }, "source_1")
        assert v["status"] == "passed"
        assert any(w["field"] == "timestamp" for w in v["warnings"])

    async def test_duplicate_id(self, validator):
        await validator.validate({
            "type": "economic_event", "id": "dup",
            "currency": "USD", "event_name": "Test",
            "impact_level": "high",
        }, "source_1")
        v = await validator.validate({
            "type": "economic_event", "id": "dup",
            "currency": "EUR", "event_name": "Test2",
            "impact_level": "low",
        }, "source_1")
        assert any(w["field"] == "id" for w in v["warnings"])


class TestMarketStatusValidation:
    async def test_valid_market_status(self, validator):
        v = await validator.validate({
            "type": "market_status",
            "id": "ms1",
            "exchange": "CME",
            "symbol": "ES",
            "is_open": True,
        }, "source_1")
        assert v["status"] == "passed"

    async def test_missing_fields(self, validator):
        v = await validator.validate({"type": "market_status", "id": "ms2"}, "source_1")
        assert v["status"] == "rejected"
        assert any(e["field"] == "exchange" for e in v["errors"])


class TestVolatilityValidation:
    async def test_valid_volatility(self, validator):
        v = await validator.validate({
            "type": "volatility", "id": "v1",
            "symbol": "VIX", "value": 15.5,
        }, "source_1")
        assert v["status"] == "passed"

    async def test_invalid_impact(self, validator):
        v = await validator.validate({
            "type": "volatility", "id": "v2",
            "symbol": "VIX", "value": 15.5,
            "impact_level": "extreme",
        }, "source_1")
        assert v["status"] == "passed"
        assert any(w["field"] == "impact_level" for w in v["warnings"])


class TestCotValidation:
    async def test_valid_cot(self, validator):
        v = await validator.validate({
            "type": "cot", "id": "cot1",
            "symbol": "EUR", "long_positions": 100,
            "short_positions": 50,
        }, "source_1")
        assert v["status"] == "passed"

    async def test_missing_positions(self, validator):
        v = await validator.validate({
            "type": "cot", "id": "cot2", "symbol": "GBP",
        }, "source_1")
        assert v["status"] == "rejected"
