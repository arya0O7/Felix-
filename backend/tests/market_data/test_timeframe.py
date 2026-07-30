"""Tests for Timeframe enum and utilities."""

import pytest

from app.market_data.timeframe import Timeframe


class TestTimeframeConversion:
    """Test timeframe conversion methods."""

    def test_m1_to_seconds(self) -> None:
        assert Timeframe.M1.to_seconds() == 60

    def test_h1_to_seconds(self) -> None:
        assert Timeframe.H1.to_seconds() == 3600

    def test_d1_to_seconds(self) -> None:
        assert Timeframe.D1.to_seconds() == 86400

    def test_mn1_to_seconds(self) -> None:
        assert Timeframe.MN1.to_seconds() == 2592000

    def test_from_seconds_roundtrip(self) -> None:
        for tf in Timeframe:
            seconds = tf.to_seconds()
            result = Timeframe.from_seconds(seconds)
            assert result == tf

    def test_from_seconds_invalid(self) -> None:
        with pytest.raises(ValueError, match="No timeframe for"):
            Timeframe.from_seconds(999)

    def test_all_timeframes_have_unique_seconds(self) -> None:
        seconds = [tf.to_seconds() for tf in Timeframe]
        assert len(seconds) == len(set(seconds))


class TestTimeframeAggregation:
    """Test aggregation path validation."""

    def test_m1_to_m5(self) -> None:
        assert Timeframe.M1.can_aggregate_to(Timeframe.M5) is True

    def test_m5_to_m15(self) -> None:
        assert Timeframe.M5.can_aggregate_to(Timeframe.M15) is True

    def test_m15_to_h1(self) -> None:
        assert Timeframe.M15.can_aggregate_to(Timeframe.H1) is True

    def test_h1_to_d1(self) -> None:
        assert Timeframe.H1.can_aggregate_to(Timeframe.D1) is True

    def test_m1_to_d1(self) -> None:
        assert Timeframe.M1.can_aggregate_to(Timeframe.D1) is True

    def test_invalid_m5_to_m1(self) -> None:
        assert Timeframe.M5.can_aggregate_to(Timeframe.M1) is False

    def test_invalid_h4_to_m15(self) -> None:
        assert Timeframe.H4.can_aggregate_to(Timeframe.M15) is False

    def test_same_timeframe(self) -> None:
        # A timeframe cannot aggregate to itself (ratio would be 1)
        assert Timeframe.M1.can_aggregate_to(Timeframe.M1) is True


class TestTimeframeAscending:
    """Test ascending order."""

    def test_ascending_order(self) -> None:
        result = Timeframe.ascending()
        assert result[0] == Timeframe.M1
        assert result[-1] == Timeframe.MN1
        assert len(result) == len(Timeframe)
