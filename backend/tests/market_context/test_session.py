"""Tests for SessionAnalyzer."""

from datetime import datetime, timezone

from app.market_context.session import SessionAnalyzer


class TestSessionAnalyzer:
    def test_london_ny_overlap(self):
        analyzer = SessionAnalyzer()
        # Monday 14:00 UTC -> Overlap
        dt = datetime(2024, 1, 15, 14, 0, tzinfo=timezone.utc)
        res = analyzer.analyze_session(dt)

        assert res.session == "London/New York Overlap"
        assert res.expected_liquidity == "Peak"
        assert res.is_overlap is True
        assert res.is_market_open is True

    def test_asian_session(self):
        analyzer = SessionAnalyzer()
        # Monday 04:00 UTC -> Asian Session
        dt = datetime(2024, 1, 15, 4, 0, tzinfo=timezone.utc)
        res = analyzer.analyze_session(dt)

        assert res.session == "Asian Session"
        assert res.expected_liquidity == "Moderate"
        assert res.is_overlap is False
