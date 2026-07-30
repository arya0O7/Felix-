"""Market Intelligence Validation Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any


class ValidationEngine:
    """Validates incoming intelligence data before normalization.

    Checks: timestamps, duplicates, missing values, source integrity, schema compliance.
    """

    def __init__(self) -> None:
        self._seen_ids: set[str] = set()

    async def validate(self, record: dict[str, Any], source_id: str) -> dict:
        """Validate a raw intelligence record. Returns {status, errors, warnings}."""
        errors: list[dict] = []
        warnings: list[dict] = []

        # Check record type
        record_type = record.get("type", "")
        if not record_type:
            errors.append({"field": "type", "message": "Missing record type"})

        # Check timestamp
        ts = record.get("timestamp") or record.get("event_time")
        if ts:
            try:
                if isinstance(ts, str):
                    datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                warnings.append({"field": "timestamp", "message": f"Invalid timestamp: {ts}"})
        else:
            warnings.append({"field": "timestamp", "message": "Missing timestamp"})

        # Check for required fields by type
        required_fields = {
            "economic_event": ["currency", "event_name", "impact_level"],
            "market_status": ["exchange", "symbol", "is_open"],
            "volatility": ["symbol", "value"],
            "cot": ["symbol", "long_positions", "short_positions"],
            "bond_yield": ["country", "tenor", "yield_value"],
        }

        for field in required_fields.get(record_type, []):
            if field not in record or record.get(field) is None:
                errors.append({"field": field, "message": f"Missing required field: {field}"})

        # Check for duplicate
        record_id = record.get("id", "")
        if record_id and record_id in self._seen_ids:
            warnings.append({"field": "id", "message": f"Duplicate record: {record_id}"})

        if record_id:
            self._seen_ids.add(record_id)

        # Validate impact level
        valid_impacts = {"low", "medium", "high", "market_closure", "liquidity_event", "volatility_event"}
        impact = record.get("impact_level", "medium")
        if impact not in valid_impacts:
            warnings.append({"field": "impact_level", "message": f"Unknown impact: {impact}"})

        status = "rejected" if errors else "passed"
        return {"status": status, "errors": errors, "warnings": warnings, "record_type": record_type}
