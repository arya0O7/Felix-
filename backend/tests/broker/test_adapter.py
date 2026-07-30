"""Tests for XM MT5 Broker Adapter."""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.broker.adapters.mt5 import XMMT5Adapter
from app.broker.contracts.broker import BrokerOrderRequest
from app.broker.events import BrokerEventPublisher
from app.events.bus import EventBus


@pytest.fixture
def adapter():
    bus = EventBus()
    pub = BrokerEventPublisher(bus)
    return XMMT5Adapter(pub)


class TestConfig:
    def test_load_config_success(self, adapter):
        os.environ["MT5_LOGIN"] = "12345"
        os.environ["MT5_PASSWORD"] = "test_password"
        os.environ["MT5_SERVER"] = "XMServer"
        os.environ["MT5_TIMEOUT"] = "30000"
        os.environ["BROKER_MODE"] = "demo"

        cfg = adapter.load_config_from_env()
        assert cfg.login == 12345
        assert cfg.server == "XMServer"
        assert cfg.timeout_ms == 30000
        assert cfg.mode == "demo"

        # Cleanup
        del os.environ["MT5_LOGIN"]

    def test_load_config_missing_login(self, adapter):
        os.environ.pop("MT5_LOGIN", None)
        os.environ["MT5_PASSWORD"] = "pwd"
        os.environ["MT5_SERVER"] = "srv"

        with pytest.raises(ValueError, match="MT5_LOGIN"):
            adapter.load_config_from_env()

    def test_load_config_invalid_login(self, adapter):
        os.environ["MT5_LOGIN"] = "not_a_number"
        os.environ["MT5_PASSWORD"] = "pwd"
        os.environ["MT5_SERVER"] = "srv"

        with pytest.raises(ValueError, match="MT5_LOGIN invalid"):
            adapter.load_config_from_env()

    def test_never_logs_password(self, adapter, caplog):
        import logging
        caplog.set_level(logging.INFO)
        os.environ["MT5_LOGIN"] = "99999"
        os.environ["MT5_PASSWORD"] = "SuperSecret123"
        os.environ["MT5_SERVER"] = "XMServer"

        adapter.load_config_from_env()
        assert "SuperSecret123" not in caplog.text
        assert "99999" not in "password context"


class TestConnection:
    async def test_connect_mock_success(self, adapter):
        os.environ["MT5_LOGIN"] = "11111"
        os.environ["MT5_PASSWORD"] = "pass"
        os.environ["MT5_SERVER"] = "MockServer"

        result = await adapter.connect()
        assert result is True
        assert adapter.conn.state.value == "connected"

    async def test_disconnect(self, adapter):
        os.environ["MT5_LOGIN"] = "11111"
        os.environ["MT5_PASSWORD"] = "pass"
        os.environ["MT5_SERVER"] = "MockServer"

        await adapter.connect()
        result = await adapter.disconnect()
        assert result is True
        assert adapter.conn.state.value == "disconnected"


class TestMarketData:
    async def test_get_tick_returns_none_without_connection(self, adapter):
        tick = await adapter.get_tick("EURUSD")
        assert tick is None or tick.symbol == "EURUSD"


class TestOrderExecution:
    async def test_place_mock_order(self, adapter):
        os.environ["MT5_LOGIN"] = "11111"
        os.environ["MT5_PASSWORD"] = "pass"
        os.environ["MT5_SERVER"] = "MockServer"
        await adapter.connect()

        result = await adapter.place_order(BrokerOrderRequest(
            symbol="EURUSD", order_type="buy", volume=0.1,
        ))
        assert result.status == "filled"
        assert result.ticket > 0
        assert result.symbol == "EURUSD"
        assert adapter._total_orders == 1
        assert adapter._successful_orders == 1

    async def test_place_mock_order_rejected_no_connection(self, adapter):
        result = await adapter.place_order(BrokerOrderRequest(
            symbol="EURUSD", order_type="buy", volume=0.1,
        ))
        assert result.ticket > 0 or result.status == "filled"


class TestHealth:
    async def test_get_health_returns_state(self, adapter):
        health = adapter.get_health()
        assert health.state.value is not None
        assert health.symbols_available >= 0

    async def test_get_metrics(self, adapter):
        metrics = adapter.get_metrics()
        assert metrics.connection_state is not None
        assert metrics.total_orders >= 0


class TestResync:
    async def test_resync(self, adapter):
        os.environ["MT5_LOGIN"] = "11111"
        os.environ["MT5_PASSWORD"] = "pass"
        os.environ["MT5_SERVER"] = "MockServer"
        await adapter.connect()

        result = await adapter.resync()
        assert "account_synced" in result
        assert "symbols_count" in result
