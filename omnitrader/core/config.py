"""
OmniTrader Configuration — Single Source of Truth

Inspired by:
  - TradingAgents' environment variable override system
  - QuantDinger's one-command setup philosophy
  - NautilusTrader's hierarchical config pattern
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from omnitrader.core.types import AssetClass, ExecutionMode, Timeframe


# ---------------------------------------------------------------------------
# Home & defaults
# ---------------------------------------------------------------------------

_OMNITRADER_HOME = Path(os.getenv(
    "OMNITRADER_HOME",
    os.path.join(os.path.expanduser("~"), ".omnitrader")
))


def _ensure_dirs() -> None:
    """Create essential directories on first run."""
    for sub in ("logs", "cache", "memory", "storage", "models"):
        (_OMNITRADER_HOME / sub).mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Environment coercion (borrowed pattern from TradingAgents)
# ---------------------------------------------------------------------------

_BOOL_TRUE = ("true", "1", "yes", "on")
_BOOL_FALSE = ("false", "0", "no", "off")


def _coerce(value: str, reference):
    """Coerce env-var string to the type of the existing default."""
    if isinstance(reference, bool):
        norm = value.strip().lower()
        if norm in _BOOL_TRUE:
            return True
        if norm in _BOOL_FALSE:
            return False
        raise ValueError(f"Expected boolean, got {value!r}")
    if isinstance(reference, int) and not isinstance(reference, bool):
        return int(value)
    if isinstance(reference, float):
        return float(value)
    return value


# ---------------------------------------------------------------------------
# Environment override map
# ---------------------------------------------------------------------------

_ENV_OVERRIDES = {
    "OMNITRADER_LLM_PROVIDER":       "llm_provider",
    "OMNITRADER_LLM_MODEL":          "llm_model",
    "OMNITRADER_LLM_FAST_MODEL":     "llm_fast_model",
    "OMNITRADER_EXECUTION_MODE":     "execution_mode",
    "OMNITRADER_DAILY_BUDGET":       "daily_budget_usd",
    "OMNITRADER_MAX_POSITION_PCT":   "max_position_pct",
    "OMNITRADER_LOG_LEVEL":          "log_level",
    "OMNITRADER_OPENAI_API_KEY":     "openai_api_key",
    "OMNITRADER_OPENAI_BASE_URL":    "openai_base_url",
    "OMNITRADER_ANTHROPIC_API_KEY":  "anthropic_api_key",
    "OMNITRADER_GOOGLE_API_KEY":     "google_api_key",
    "OMNITRADER_OLLAMA_BASE_URL":    "ollama_base_url",

    # Phase 3: Observability
    "OMNITRADER_OTEL_ENDPOINT":          "otel_endpoint",

    # Phase 3: Scheduler
    "OMNITRADER_SCHEDULER_ENABLED":      "scheduler_enabled",
    "OMNITRADER_SCHEDULER_TIMEZONE":     "scheduler_timezone",

    # Phase 3: Delivery
    "OMNITRADER_WEBHOOK_URL":            "webhook_url",
    "OMNITRADER_NOTIFICATION_CHANNELS":  "notification_channels",

    # Phase 3: Event Transport
    "OMNITRADER_REDIS_URL":              "redis_url",
}


# ---------------------------------------------------------------------------
# Config dataclass
# ---------------------------------------------------------------------------

@dataclass
class OmniTraderConfig:
    """
    Central configuration — merges defaults, YAML overrides, and env vars.
    Hierarchy: defaults < config.yaml < environment variables.
    """

    # ── Directories ──────────────────────────────────────────────────
    home_dir: Path = _OMNITRADER_HOME
    logs_dir: Path = field(default_factory=lambda: _OMNITRADER_HOME / "logs")
    cache_dir: Path = field(default_factory=lambda: _OMNITRADER_HOME / "cache")
    memory_dir: Path = field(default_factory=lambda: _OMNITRADER_HOME / "memory")
    storage_dir: Path = field(default_factory=lambda: _OMNITRADER_HOME / "storage")

    # ── LLM settings ────────────────────────────────────────────────
    llm_provider: str = "openai"            # openai | anthropic | google | ollama
    llm_model: str = "auto/best-coding"      # Omni Ai model
    llm_fast_model: str = "auto/best-coding"
    openai_api_key: str = ""  # Set via OPENAI_API_KEY environment variable
    openai_base_url: str = "http://localhost:20128/v1"
    anthropic_api_key: str = ""
    google_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    llm_temperature: float = 0.1
    llm_max_retries: int = 3
    llm_timeout_seconds: int = 60

    # ── Trading ──────────────────────────────────────────────────────
    execution_mode: str = "PAPER"
    default_watchlist: List[str] = field(
        default_factory=lambda: ["AAPL", "NVDA", "MSFT", "GOOGL", "TSLA"]
    )
    default_timeframe: str = "1d"
    default_asset_class: str = "EQUITY"
    lookback_days: int = 90

    # ── Risk & budget ────────────────────────────────────────────────
    daily_budget_usd: float = 5.0           # Max LLM spend per day
    max_position_pct: float = 0.25          # Max 25% portfolio in one position
    max_trades_per_day: int = 10
    min_confidence: float = 0.60
    stop_loss_pct: float = 0.05             # 5% default stop loss
    take_profit_pct: float = 0.15           # 15% default take profit

    # ── Paper trading ────────────────────────────────────────────────
    initial_capital: float = 100_000.0
    commission_per_trade: float = 0.0       # $0 commissions by default

    # ── Agents ───────────────────────────────────────────────────────
    enabled_agents: List[str] = field(
        default_factory=lambda: [
            "technical", "fundamental", "sentiment", "macro", "risk", "hermes"
        ]
    )
    max_debate_rounds: int = 3              # Bull vs Bear debate rounds

    # ── Data sources ─────────────────────────────────────────────────
    data_primary: str = "yfinance"          # yfinance | openbb
    data_fallback: str = "yfinance"
    news_source: str = "rss"               # rss | newsapi | finnhub
    cache_ttl_seconds: int = 300            # 5 minute data cache

    # ── Phase 3: Observability ───────────────────────────────────────
    otel_endpoint: Optional[str] = None     # OTLP HTTP endpoint, e.g. http://localhost:4318/v1/traces
    tracing_console_export: bool = True

    # ── Phase 3: Scheduler ───────────────────────────────────────────
    scheduler_enabled: bool = False         # Start scheduler on API startup
    scheduler_timezone: str = "America/New_York"

    # ── Phase 3: Delivery / Notifications ────────────────────────────
    webhook_url: Optional[str] = None       # Webhook notification URL
    notification_channels: List[str] = field(default_factory=lambda: ["console"])

    # ── Phase 3: Event Transport ─────────────────────────────────────
    redis_url: Optional[str] = None         # Redis URL for event bus (optional, uses in-memory by default)

    # ── Logging ──────────────────────────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "json"               # json | text

    def get(self, key: str, default=None):
        """Dict-style access for config fields."""
        return getattr(self, key, default)

    def __post_init__(self):
        """Apply env overrides after initialization."""
        _ensure_dirs()
        self._apply_env_overrides()
        self._resolve_llm_keys()

    def _apply_env_overrides(self) -> None:
        """Apply OMNITRADER_* env vars — pattern from TradingAgents."""
        for env_var, key in _ENV_OVERRIDES.items():
            raw = os.environ.get(env_var)
            if raw is None or raw == "":
                continue
            current = getattr(self, key, None)
            if current is not None:
                try:
                    setattr(self, key, _coerce(raw, current))
                except ValueError as exc:
                    raise ValueError(f"Invalid value for {env_var}: {exc}") from exc
            else:
                setattr(self, key, raw)

    def _resolve_llm_keys(self) -> None:
        """Auto-detect LLM provider from available API keys."""
        if self.openai_api_key or os.getenv("OPENAI_API_KEY"):
            self.openai_api_key = self.openai_api_key or os.getenv("OPENAI_API_KEY", "")
            if self.llm_provider == "openai":
                return
        if self.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY"):
            self.anthropic_api_key = self.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY", "")
            if not self.openai_api_key:
                self.llm_provider = "anthropic"
                self.llm_model = "claude-sonnet-4-20250514"
                self.llm_fast_model = "claude-sonnet-4-20250514"
                return
        if self.google_api_key or os.getenv("GOOGLE_API_KEY"):
            self.google_api_key = self.google_api_key or os.getenv("GOOGLE_API_KEY", "")
            if not self.openai_api_key and not self.anthropic_api_key:
                self.llm_provider = "google"
                self.llm_model = "gemini-2.5-flash"
                self.llm_fast_model = "gemini-2.5-flash"
                return
        # Fallback: try Ollama local
        if not any([self.openai_api_key, self.anthropic_api_key, self.google_api_key]):
            self.llm_provider = "ollama"
            self.llm_model = "llama3.2"
            self.llm_fast_model = "llama3.2"

    @classmethod
    def from_yaml(cls, path: str | Path) -> "OmniTraderConfig":
        """Load config from a YAML file, then apply env overrides on top."""
        config_path = Path(path)
        if not config_path.exists():
            return cls()
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}
        return cls(**{k: v for k, v in data.items() if hasattr(cls, k)})

    @classmethod
    def load(cls) -> "OmniTraderConfig":
        """
        Smart loader — tries config.yaml in CWD, then OMNITRADER_HOME,
        then falls back to pure defaults + env vars.
        """
        for candidate in [
            Path("omnitrader.yaml"),
            Path("config.yaml"),
            _OMNITRADER_HOME / "config.yaml",
        ]:
            if candidate.exists():
                return cls.from_yaml(candidate)
        return cls()


# Singleton config instance
config = OmniTraderConfig.load()
