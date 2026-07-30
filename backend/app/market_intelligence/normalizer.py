"""Market Intelligence Normalization Engine."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any


class NormalizationEngine:
    """Converts raw external data into Hermes X standard schemas.

    Every downstream engine consumes only normalized events.
    """

    def normalize(self, record: dict[str, Any]) -> dict[str, Any]:
        """Normalize a raw record to standard format."""
        record_type = record.get("type", "unknown")

        normalizers = {
            "economic_event": self._normalize_economic_event,
            "market_status": self._normalize_market_status,
            "volatility": self._normalize_volatility,
            "cot": self._normalize_cot,
            "bond_yield": self._normalize_bond_yield,
        }

        normalizer = normalizers.get(record_type, self._normalize_generic)
        return normalizer(record)

    def _normalize_timestamp(self, value: Any) -> str:
        if isinstance(value, str):
            return value.replace("Z", "+00:00")
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    def _normalize_symbol(self, symbol: str) -> str:
        return re.sub(r"[^A-Z0-9_/]", "", symbol.upper().strip())

    def _normalize_currency(self, currency: str) -> str:
        return currency.upper().strip()[:8]

    def _normalize_economic_event(self, raw: dict) -> dict:
        return {
            "type": "economic_event",
            "id": raw.get("id", raw.get("event_id", "")),
            "source_id": raw.get("source_id", ""),
            "currency": self._normalize_currency(raw.get("currency", raw.get("country", ""))),
            "event_name": raw.get("event_name", raw.get("title", raw.get("name", ""))),
            "event_time": self._normalize_timestamp(
                raw.get("event_time", raw.get("timestamp", raw.get("date", "")))
            ),
            "impact_level": raw.get("impact_level", raw.get("impact", "medium")),
            "previous_value": raw.get("previous_value", raw.get("previous", raw.get("prev", ""))),
            "forecast_value": raw.get("forecast_value", raw.get("forecast", raw.get("exp"))),
            "actual_value": raw.get("actual_value", raw.get("actual", "")),
            "category": raw.get("category", "economic"),
            "description": raw.get("description", raw.get("notes", "")),
            "is_high_impact": raw.get("is_high_impact", raw.get("impact_level", "") == "high" or False),
        }

    def _normalize_market_status(self, raw: dict) -> dict:
        return {
            "type": "market_status",
            "id": raw.get("id", ""),
            "source_id": raw.get("source_id", ""),
            "exchange": raw.get("exchange", "").upper(),
            "symbol": self._normalize_symbol(raw.get("symbol", "")),
            "status_date": raw.get("status_date", raw.get("date", "")),
            "is_open": bool(raw.get("is_open", raw.get("open", True))),
            "reason": raw.get("reason", raw.get("notes", "")),
            "open_time": raw.get("open_time"),
            "close_time": raw.get("close_time"),
            "is_holiday": bool(raw.get("is_holiday", False)),
        }

    def _normalize_volatility(self, raw: dict) -> dict:
        return {
            "type": "volatility",
            "id": raw.get("id", ""),
            "source_id": raw.get("source_id", ""),
            "symbol": self._normalize_symbol(raw.get("symbol", "")),
            "value": float(raw.get("value", raw.get("price", raw.get("close", 0)))),
            "change_pct": float(raw.get("change_pct", raw.get("change", 0))),
            "timestamp": self._normalize_timestamp(
                raw.get("timestamp", raw.get("date", datetime.now(timezone.utc).isoformat()))
            ),
        }

    def _normalize_cot(self, raw: dict) -> dict:
        return {
            "type": "cot",
            "id": raw.get("id", ""),
            "source_id": raw.get("source_id", ""),
            "symbol": self._normalize_symbol(raw.get("symbol", "")),
            "report_date": raw.get("report_date", raw.get("date", raw.get("week", ""))),
            "long_positions": int(raw.get("long_positions", raw.get("long", 0))),
            "short_positions": int(raw.get("short_positions", raw.get("short", 0))),
            "change_long": raw.get("change_long"),
            "change_short": raw.get("change_short"),
        }

    def _normalize_bond_yield(self, raw: dict) -> dict:
        return {
            "type": "bond_yield",
            "id": raw.get("id", ""),
            "source_id": raw.get("source_id", ""),
            "country": raw.get("country", "").upper(),
            "tenor": raw.get("tenor", raw.get("maturity", "10Y")).strip(),
            "yield_value": float(raw.get("yield_value", raw.get("yield", raw.get("rate", 0)))),
            "change_bps": float(raw.get("change_bps", raw.get("change", 0))),
            "timestamp": self._normalize_timestamp(
                raw.get("timestamp", raw.get("date", datetime.now(timezone.utc).isoformat()))
            ),
        }

    def _normalize_generic(self, raw: dict) -> dict:
        return {**raw, "type": raw.get("type", "unknown")}
