"""
OmniTrader Structured Logger — JSON audit-grade logging

Provides structured JSON output for production observability and
human-readable colored output for development. All log entries include
a correlation_id for distributed trace stitching.
"""

from __future__ import annotations

import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class StructuredFormatter(logging.Formatter):
    """
    JSON-structured log formatter for production audit trails.
    Each line is a valid JSON object consumable by Loki, ELK, etc.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Attach extra context fields
        for key in ("correlation_id", "ticker", "agent", "component",
                     "duration_ms", "confidence", "action", "error_type"):
            value = getattr(record, key, None)
            if value is not None:
                log_entry[key] = value

        # Attach exception info
        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = {
                "type": type(record.exc_info[1]).__name__,
                "message": str(record.exc_info[1]),
            }

        return json.dumps(log_entry, default=str)


class ColoredFormatter(logging.Formatter):
    """Human-friendly colored formatter for terminal development."""

    COLORS = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[1;31m", # Bold Red
    }
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, "")
        ts = datetime.now().strftime("%H:%M:%S")

        parts = [
            f"{self.DIM}{ts}{self.RESET}",
            f"{color}{record.levelname:8s}{self.RESET}",
        ]

        # Component/agent prefix
        component = getattr(record, "component", None)
        agent = getattr(record, "agent", None)
        prefix = component or agent
        if prefix:
            parts.append(f"{self.BOLD}[{prefix}]{self.RESET}")

        parts.append(record.getMessage())

        # Ticker highlight
        ticker = getattr(record, "ticker", None)
        if ticker:
            parts.append(f"({ticker})")

        return " ".join(parts)


def get_logger(
    name: str,
    level: str = "INFO",
    fmt: str = "text",
    component: Optional[str] = None,
) -> logging.Logger:
    """
    Create a configured OmniTrader logger.

    Args:
        name: Logger name (usually __name__)
        level: Log level string
        fmt: 'json' for structured output, 'text' for colored terminal
        component: Optional component tag (e.g. 'orchestrator', 'technical_agent')
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    if fmt == "json":
        handler.setFormatter(StructuredFormatter())
    else:
        handler.setFormatter(ColoredFormatter())

    logger.addHandler(handler)
    logger.propagate = False

    return logger


def create_correlation_id() -> str:
    """Generate a unique correlation ID for request tracing."""
    return str(uuid.uuid4())[:12]


# Module-level convenience
log = get_logger("omnitrader", level="INFO", fmt="text")
