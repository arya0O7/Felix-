"""AI Configuration — per-workflow model and parameter settings."""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

# Default AI configuration for Hermes X AI Provider
DEFAULT_AI_CONFIG: dict[str, Any] = {
    "display_name": "Hermes X Ai",
    "default_model": os.environ.get("HERMES_AI_DEFAULT_MODEL", "auto/best-fast"),
    "default_temperature": 0.2,
    "default_max_tokens": 4096,
    "workflows": {
        "copilot": {"model": "auto/best-fast", "temperature": 0.2, "max_tokens": 4096},
        "trade_explainer": {"model": "auto/best-fast", "temperature": 0.1, "max_tokens": 2048},
        "risk_summary": {"model": "auto/best-fast", "temperature": 0.2, "max_tokens": 2048},
        "market_summary": {"model": "auto/best-fast", "temperature": 0.3, "max_tokens": 2048},
        "replay_analysis": {"model": "auto/best-fast", "temperature": 0.1, "max_tokens": 4096},
        "research": {"model": "auto/best-fast", "temperature": 0.0, "max_tokens": 8192},
        "portfolio_health": {"model": "auto/best-fast", "temperature": 0.2, "max_tokens": 2048},
        "vision": {"model": "auto/best-fast", "temperature": 0.2, "max_tokens": 4096},
    },
    "providers": {
        "openai": {
            "display_name": "Hermes X Ai",
            "api_key": os.environ.get("HERMES_AI_API_KEY", "sk-cf673c9096fa0cce-c2d85e-3ac60716"),
            "base_url": os.environ.get("HERMES_AI_BASE_URL", "http://localhost:20128/v1"),
            "model_id": "auto/best-fast",
        },
        "anthropic": {
            "api_key_env": "ANTHROPIC_API_KEY",
        },
        "ollama": {
            "base_url": os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
        },
    },
    "cache": {
        "enabled": True,
        "ttl_seconds": 300,
        "max_size": 1000,
    },
    "permissions": {
        "default_role": "guest",
    },
}


class AIConfig:
    """Manages AI platform configuration.

    Every AI workflow is configurable without code changes.
    Config can be loaded from env, file, or overridden per-request.
    """

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or dict(DEFAULT_AI_CONFIG)
        self._load_from_env()

    def _load_from_env(self) -> None:
        """Override config from environment variables."""
        if model := os.environ.get("HERMES_AI_DEFAULT_MODEL"):
            self._config["default_model"] = model
        if temp := os.environ.get("HERMES_AI_TEMPERATURE"):
            self._config["default_temperature"] = float(temp)
        if max_tok := os.environ.get("HERMES_AI_MAX_TOKENS"):
            self._config["default_max_tokens"] = int(max_tok)

    def get_workflow_config(self, workflow: str) -> dict[str, Any]:
        """Get config for a specific workflow, falling back to defaults."""
        workflows = self._config.get("workflows", {})
        defaults = {
            "model": self._config.get("default_model", "auto/best-fast"),
            "temperature": self._config.get("default_temperature", 0.2),
            "max_tokens": self._config.get("default_max_tokens", 4096),
        }
        return {**defaults, **workflows.get(workflow, {})}

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def set_workflow(self, workflow: str, config: dict[str, Any]) -> None:
        self._config.setdefault("workflows", {})[workflow] = config

    def to_dict(self) -> dict[str, Any]:
        return dict(self._config)


_config: AIConfig | None = None


def get_ai_config() -> AIConfig:
    global _config
    if _config is None:
        _config = AIConfig()
    return _config
