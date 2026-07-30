"""Tests for the delivery router and channels."""

import pytest

from omnitrader.delivery.channels import ConsoleChannel, DeliveryChannel
from omnitrader.delivery.router import DeliveryRouter


class TestConsoleChannel:

    def test_notify_returns_true(self, capsys):
        ch = ConsoleChannel()
        assert ch.notify("Test Title", "Test body") is True
        captured = capsys.readouterr()
        assert "Test Title" in captured.out

    def test_severity_filter(self):
        ch = ConsoleChannel()
        assert ch.should_deliver("debug") is True  # console has min_severity=debug
        assert ch.should_deliver("critical") is True


class TestDeliveryRouter:

    def test_default_has_console(self):
        router = DeliveryRouter()
        assert "console" in router.channel_names

    def test_notify_returns_results(self, capsys):
        router = DeliveryRouter()
        results = router.notify("Hello", "World", severity="info")
        assert results["console"] is True

    def test_remove_channel(self):
        router = DeliveryRouter()
        assert router.remove_channel("console") is True
        assert "console" not in router.channel_names
        assert router.remove_channel("nonexistent") is False

    def test_severity_filtering(self, capsys):
        """Channels only receive events at or above their min_severity."""

        class HighOnlyChannel(DeliveryChannel):
            def __init__(self):
                super().__init__(name="high_only", min_severity="error")

            def notify(self, title, body, severity="info", metadata=None):
                return True

        router = DeliveryRouter()
        router.add_channel(HighOnlyChannel())

        results = router.notify("Low priority", "body", severity="info")
        assert "high_only" not in results  # filtered out by severity

        results = router.notify("High priority", "body", severity="error")
        assert results.get("high_only") is True
