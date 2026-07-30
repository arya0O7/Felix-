"""Strategy plugins consuming the separated signal layer."""

from .base import BaseStrategy, Strategy, StrategyProtocol
from .breakout import BreakoutStrategy
from .momentum import MomentumStrategy

__all__ = [
    "BaseStrategy",
    "BreakoutStrategy",
    "MomentumStrategy",
    "Strategy",
    "StrategyProtocol",
]
