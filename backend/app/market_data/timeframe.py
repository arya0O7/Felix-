"""Timeframe enum and related utilities.

Architectural decision: Timeframes are represented as standardized string
constants that map directly to MT5 timeframe identifiers. This allows
provider-agnostic code throughout the system while maintaining compatibility
with MT5's naming conventions. The enum also supports aggregation from
smaller to larger timeframes.
"""

from enum import Enum


class Timeframe(str, Enum):
    """Standardized timeframe identifiers.

    Values use MT5-compatible naming for direct mapping. All downstream
    code references these constants rather than raw strings.
    """

    M1 = "M1"       # 1 minute
    M5 = "M5"       # 5 minutes
    M15 = "M15"     # 15 minutes
    M30 = "M30"     # 30 minutes
    H1 = "H1"       # 1 hour
    H4 = "H4"       # 4 hours
    D1 = "D1"       # 1 day
    W1 = "W1"       # 1 week
    MN1 = "MN1"     # 1 month

    def to_seconds(self) -> int:
        """Convert timeframe to seconds for aggregation calculations."""
        _map = {
            "M1": 60,
            "M5": 300,
            "M15": 900,
            "M30": 1800,
            "H1": 3600,
            "H4": 14400,
            "D1": 86400,
            "W1": 604800,
            "MN1": 2592000,
        }
        return _map[self.value]

    @classmethod
    def from_seconds(cls, seconds: int) -> "Timeframe":
        """Convert seconds back to a Timeframe enum member."""
        _reverse = {
            60: cls.M1,
            300: cls.M5,
            900: cls.M15,
            1800: cls.M30,
            3600: cls.H1,
            14400: cls.H4,
            86400: cls.D1,
            604800: cls.W1,
            2592000: cls.MN1,
        }
        if seconds not in _reverse:
            msg = f"No timeframe for {seconds} seconds"
            raise ValueError(msg)
        return _reverse[seconds]

    def can_aggregate_to(self, target: "Timeframe") -> bool:
        """Check if this timeframe can be aggregated into the target.

        Aggregation is only valid when the target is a multiple of this
        timeframe (e.g., M1 -> M5, H1 -> D1).
        """
        return target.to_seconds() % self.to_seconds() == 0

    @classmethod
    def ascending(cls) -> list["Timeframe"]:
        """Return timeframes ordered from smallest to largest."""
        return [
            cls.M1, cls.M5, cls.M15, cls.M30,
            cls.H1, cls.H4, cls.D1, cls.W1, cls.MN1,
        ]
