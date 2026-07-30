"""Session Analyzer — Trading Session & Liquidity Profile Identification.

Determines current trading session (Asian, London, New York, Overlap, Open/Close)
and expected liquidity profile based on UTC timestamps.
"""

from __future__ import annotations

from datetime import datetime

from app.shared.contracts.context import SessionAnalysis


class SessionAnalyzer:
    """Analyzes trading session windows and liquidity profiles."""

    def analyze_session(self, timestamp: datetime) -> SessionAnalysis:
        """Determine session name, overlap status, and expected liquidity profile."""
        hour = timestamp.hour

        # Check Day of week (0=Mon, 6=Sun)
        is_market_open = timestamp.weekday() < 5 or (
            timestamp.weekday() == 6 and hour >= 21
        )

        is_overlap = 13 <= hour < 16

        if is_overlap:
            session = "London/New York Overlap"
            expected_liquidity = "Peak"
        elif 8 <= hour < 16:
            session = "London Session"
            expected_liquidity = "High"
        elif 13 <= hour < 21:
            session = "New York Session"
            expected_liquidity = "High"
        elif 0 <= hour < 8:
            session = "Asian Session"
            expected_liquidity = "Moderate"
        else:
            session = "Market Open/Close"
            expected_liquidity = "Low"

        utc_time = timestamp.strftime("%H:%M UTC")

        return SessionAnalysis(
            session=session,  # type: ignore[arg-type]
            utc_time=utc_time,
            expected_liquidity=expected_liquidity,  # type: ignore[arg-type]
            is_overlap=is_overlap,
            is_market_open=is_market_open,
        )
