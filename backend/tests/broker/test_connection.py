"""Tests for Broker Connection Manager."""

from unittest.mock import AsyncMock

import pytest
from app.broker.connection_manager import ConnectionManager, ConnectionState
from app.broker.events import BrokerEventPublisher
from app.events.bus import EventBus


@pytest.fixture
def conn():
    bus = EventBus()
    pub = BrokerEventPublisher(bus)
    return ConnectionManager(pub)


class TestStateInitialization:
    def test_starts_initializing(self, conn):
        assert conn.state == ConnectionState.INITIALIZING

    def test_set_state_updates(self, conn):
        conn.set_state(ConnectionState.CONNECTED)
        assert conn.state == ConnectionState.CONNECTED
        assert conn._connected_at is not None

    def test_set_state_disconnected(self, conn):
        conn.set_state(ConnectionState.CONNECTED)
        conn.set_state(ConnectionState.DISCONNECTED)
        assert conn.state == ConnectionState.DISCONNECTED


class TestUptime:
    def test_uptime_zero_when_not_connected(self, conn):
        assert conn.uptime_seconds == 0.0

    def test_uptime_increases_after_connect(self, conn):
        conn.set_state(ConnectionState.CONNECTED)
        assert conn.uptime_seconds > 0.0


class TestReconnect:
    async def test_stop_reconnect(self, conn):
        conn.set_state(ConnectionState.DISCONNECTED)
        conn.stop_reconnect()
        assert conn._running is False

    async def test_reconnect_loop_stops_when_connected(self, conn):
        conn.set_state(ConnectionState.DISCONNECTED)
        async def mock_connect():
            conn.set_state(ConnectionState.CONNECTED)
            return True
        await conn.start_reconnect_loop(mock_connect)
        assert conn.state == ConnectionState.CONNECTED


class TestEvents:
    async def test_log_connection_event_error(self, conn):
        await conn.log_connection_event("error", "server", "login", "connection refused")
        assert conn._last_error == "connection refused"

    async def test_log_connection_event_success(self, conn):
        await conn.log_connection_event("connected", "server", "login")
