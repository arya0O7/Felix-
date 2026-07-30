"""
Delivery channels — notification sinks for different transport methods.

Each channel implements a simple notify() interface. The router decides
which channels receive based on severity and configuration.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

log = logging.getLogger(__name__)


class DeliveryChannel(ABC):
    """Base class for all notification channels."""

    def __init__(self, name: str, enabled: bool = True, min_severity: str = "info"):
        self.name = name
        self.enabled = enabled
        self.min_severity = min_severity
        self._severity_order = {"debug": 0, "info": 1, "warning": 2, "error": 3, "critical": 4}

    def should_deliver(self, severity: str) -> bool:
        if not self.enabled:
            return False
        return self._severity_order.get(severity, 0) >= self._severity_order.get(self.min_severity, 0)

    @abstractmethod
    def notify(
        self,
        title: str,
        body: str,
        severity: str = "info",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        ...


class ConsoleChannel(DeliveryChannel):
    """Print notifications to stdout — always available."""

    def __init__(self):
        super().__init__(name="console", enabled=True, min_severity="debug")

    def notify(
        self,
        title: str,
        body: str,
        severity: str = "info",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        icon = {"debug": "🔍", "info": "ℹ️", "warning": "⚠️", "error": "❌", "critical": "🚨"}.get(severity, "📢")
        print(f"\n{icon} [{severity.upper()}] {title}", flush=True)
        if body:
            print(f"   {body}", flush=True)
        return True


class WebhookChannel(DeliveryChannel):
    """Send notifications via HTTP POST to a webhook URL."""

    def __init__(self, url: str, enabled: bool = True, min_severity: str = "warning"):
        super().__init__(name="webhook", enabled=enabled, min_severity=min_severity)
        self._url = url

    def notify(
        self,
        title: str,
        body: str,
        severity: str = "info",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        import requests
        try:
            resp = requests.post(self._url, json={"title": title, "body": body, "severity": severity}, timeout=10)
            resp.raise_for_status()
            return True
        except Exception as exc:
            log.error(f"Webhook delivery failed: {exc}")
            return False


class TelegramChannel(DeliveryChannel):
    """Stub for Telegram bot notifications."""

    def __init__(self, bot_token: str = "", chat_id: str = "", enabled: bool = False, min_severity: str = "warning"):
        super().__init__(name="telegram", enabled=enabled, min_severity=min_severity)
        self._bot_token = bot_token
        self._chat_id = chat_id

    def notify(self, title: str, body: str, severity: str = "info", metadata: Optional[Dict[str, Any]] = None) -> bool:
        if not self._bot_token or not self._chat_id:
            log.warning("Telegram: bot_token or chat_id not configured")
            return False
        import requests
        icon = {"critical": "🚨", "error": "❌", "warning": "⚠️"}.get(severity, "ℹ️")
        try:
            resp = requests.post(
                f"https://api.telegram.org/bot{self._bot_token}/sendMessage",
                json={"chat_id": self._chat_id, "text": f"{icon} *{title}*\n{body}", "parse_mode": "Markdown"},
                timeout=10,
            )
            resp.raise_for_status()
            return True
        except Exception as exc:
            log.error(f"Telegram delivery failed: {exc}")
            return False


class DiscordChannel(DeliveryChannel):
    """Stub for Discord webhook notifications."""

    def __init__(self, webhook_url: str = "", enabled: bool = False, min_severity: str = "warning"):
        super().__init__(name="discord", enabled=enabled, min_severity=min_severity)
        self._webhook_url = webhook_url

    def notify(self, title: str, body: str, severity: str = "info", metadata: Optional[Dict[str, Any]] = None) -> bool:
        if not self._webhook_url:
            log.warning("Discord: webhook_url not configured")
            return False
        import requests
        color = {"debug": 0x808080, "info": 0x00FF00, "warning": 0xFFFF00, "error": 0xFF6600, "critical": 0xFF0000}.get(severity, 0x00FF00)
        try:
            resp = requests.post(self._webhook_url, json={"embeds": [{"title": title, "description": body, "color": color}]}, timeout=10)
            resp.raise_for_status()
            return True
        except Exception as exc:
            log.error(f"Discord delivery failed: {exc}")
            return False
