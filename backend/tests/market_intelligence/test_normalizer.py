"""Tests for Market Intelligence Normalization Engine."""

import pytest

from app.market_intelligence.normalizer import NormalizationEngine


@pytest.fixture
def normalizer():
    return NormalizationEngine()


class TestEconomicEventNormalization:
    def test_standard_economic_event(self, normalizer):
        n = normalizer.normalize({
            "type": "economic_event",
            "currency": "usd",
            "event_name": "Non-Farm Employment Change",
            "impact_level": "high",
            "previous_value": "228K",
            "forecast_value": "200K",
        })
        assert n["type"] == "economic_event"
        assert n["currency"] == "USD"
        assert n["impact_level"] == "high"
        assert n["is_high_impact"] is True

    def test_economic_event_with_raw_keys(self, normalizer):
        n = normalizer.normalize({
            "type": "economic_event",
            "country": "eur",
            "title": "ECB Rate Decision",
            "impact": "high",
            "prev": "4.50%",
        })
        assert n["currency"] == "EUR"
        assert n["event_name"] == "ECB Rate Decision"
        assert n["previous_value"] == "4.50%"


class TestMarketStatusNormalization:
    def test_standard_market_status(self, normalizer):
        n = normalizer.normalize({
            "type": "market_status",
            "exchange": "cme",
            "symbol": "es", "is_open": True,
        })
        assert n["exchange"] == "CME"
        assert n["symbol"] == "ES"
        assert n["is_open"] is True

    def test_closed_market(self, normalizer):
        n = normalizer.normalize({
            "type": "market_status",
            "exchange": "NYSE",
            "symbol": "SPY",
            "is_open": False,
            "reason": "Christmas holiday",
        })
        assert n["is_open"] is False
        assert n["reason"] == "Christmas holiday"


class TestVolatilityNormalization:
    def test_standard_volatility(self, normalizer):
        n = normalizer.normalize({
            "type": "volatility",
            "symbol": "vix",
            "value": 15.5,
            "change_pct": -2.3,
        })
        assert n["symbol"] == "VIX"
        assert n["value"] == 15.5
        assert n["change_pct"] == -2.3

    def test_volatility_with_price_key(self, normalizer):
        n = normalizer.normalize({
            "type": "volatility",
            "symbol": "vix",
            "price": 18.2,
            "change": 0.5,
        })
        assert n["value"] == 18.2


class TestCotNormalization:
    def test_standard_cot(self, normalizer):
        n = normalizer.normalize({
            "type": "cot",
            "symbol": "eur", "report_date": "2024-01-15",
            "long_positions": 10000, "short_positions": 5000,
        })
        assert n["symbol"] == "EUR"
        assert n["long_positions"] == 10000
        assert n["short_positions"] == 5000
        assert n["report_date"] == "2024-01-15"


class TestBondYieldNormalization:
    def test_standard_yield(self, normalizer):
        n = normalizer.normalize({
            "type": "bond_yield",
            "country": "us",
            "tenor": "10Y",
            "yield_value": 4.5,
            "change_bps": 2.5,
        })
        assert n["country"] == "US"
        assert n["tenor"] == "10Y"
        assert n["yield_value"] == 4.5

    def test_yield_with_alt_keys(self, normalizer):
        n = normalizer.normalize({
            "type": "bond_yield",
            "country": "de",
            "maturity": "2Y",
            "yield": 2.75,
            "change": -1.0,
        })
        assert n["country"] == "DE"
        assert n["tenor"] == "2Y"
        assert n["yield_value"] == 2.75
        assert n["change_bps"] == -1.0


class TestGenericNormalization:
    def test_unknown_type(self, normalizer):
        n = normalizer.normalize({"id": "test", "value": 42})
        assert n["type"] == "unknown"
        assert n["value"] == 42
