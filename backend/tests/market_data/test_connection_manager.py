"""Tests for the Connection Manager."""

import pytest

from app.market_data.connection_manager import ConnectionManager, MAX_RECONNECT_ATTEMPTS
from app.market_data.providers.mock import MockProvider


@pytest.fixture
def manager() -> ConnectionManager:
    return ConnectionManager()


@pytest.fixture
def mock_provider() -> MockProvider:
    return MockProvider()


class TestProviderRegistration:
    """Test provider registration and management."""

    def test_register_provider(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        assert "mock" in manager.provider_names
        assert manager.get_provider("mock") is mock_provider

    def test_duplicate_registration_raises(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        with pytest.raises(ValueError, match="already registered"):
            manager.register_provider(mock_provider)

    def test_unregister_provider(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        manager.unregister_provider("mock")
        assert "mock" not in manager.provider_names

    def test_get_unregistered_provider_raises(self, manager: ConnectionManager) -> None:
        with pytest.raises(KeyError, match="not registered"):
            manager.get_provider("nonexistent")


class TestConnectionLifecycle:
    """Test connect/disconnect."""

    @pytest.mark.asyncio
    async def test_connect_all(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        await manager.connect_all()
        assert manager.is_connected("mock") is True

    @pytest.mark.asyncio
    async def test_disconnect_all(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        await manager.connect_all()
        await manager.disconnect_all()
        assert manager.is_connected("mock") is False

    @pytest.mark.asyncio
    async def test_health_check(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        await manager.connect_all()
        status = await manager.check_health("mock")
        assert status.connected is True
        assert status.provider == "mock"

    @pytest.mark.asyncio
    async def test_check_all_health(self, manager: ConnectionManager, mock_provider: MockProvider) -> None:
        manager.register_provider(mock_provider)
        await manager.connect_all()
        statuses = await manager.check_all_health()
        assert len(statuses) == 1
        assert statuses[0].connected is True
