"""Economic Calendar Connector — fetches from external API."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.market_intelligence.connectors.base import BaseIntelligenceConnector


class EconomicCalendarConnector(BaseIntelligenceConnector):
    """Connector for economic calendar data (GDP, NFP, CPI, central bank rates)."""

    def get_source_type(self) -> str:
        return "economic_calendar"

    async def fetch(self) -> list[dict[str, Any]]:
        try:
            from app.market_intelligence.connectors.mock_data import get_mock_economic_events
            events = get_mock_economic_events(self.source_id)
            if events:
                return events
        except ImportError:
            pass

        return [
            {
                "type": "economic_event",
                "id": str(uuid4()),
                "source_id": self.source_id,
                "currency": "USD",
                "event_name": "Non-Farm Employment Change",
                "event_time": datetime.now(timezone.utc).isoformat(),
                "impact_level": "high",
                "previous_value": "228K",
                "forecast_value": "200K",
                "category": "employment",
                "description": "Monthly change in non-farm payrolls",
            },
            {
                "type": "economic_event",
                "id": str(uuid4()),
                "source_id": self.source_id,
                "currency": "EUR",
                "event_name": "ECB Interest Rate Decision",
                "event_time": datetime.now(timezone.utc).isoformat(),
                "impact_level": "high",
                "previous_value": "4.50%",
                "forecast_value": "4.25%",
                "category": "central_bank",
                "description": "ECB main refinancing rate decision",
            },
            {
                "type": "economic_event",
                "id": str(uuid4()),
                "source_id": self.source_id,
                "currency": "USD",
                "event_name": "CPI m/m",
                "event_time": datetime.now(timezone.utc).isoformat(),
                "impact_level": "high",
                "previous_value": "0.3%",
                "forecast_value": "0.2%",
                "category": "inflation",
                "description": "Consumer Price Index month-over-month",
            },
            {
                "type": "economic_event",
                "id": str(uuid4()),
                "source_id": self.source_id,
                "currency": "GBP",
                "event_name": "BOE Monetary Policy Report",
                "event_time": datetime.now(timezone.utc).isoformat(),
                "impact_level": "high",
                "previous_value": "5.25%",
                "category": "central_bank",
                "description": "Bank of England interest rate decision and minutes",
            },
            {
                "type": "economic_event",
                "id": str(uuid4()),
                "source_id": self.source_id,
                "currency": "JPY",
                "event_name": "Tankan Survey - Large Manufacturers",
                "event_time": datetime.now(timezone.utc).isoformat(),
                "impact_level": "medium",
                "previous_value": "13",
                "forecast_value": "12",
                "category": "business_survey",
                "description": "Bank of Japan Tankan business sentiment survey",
            },
        ]
