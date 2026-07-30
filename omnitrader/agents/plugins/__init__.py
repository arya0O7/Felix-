"""Specialized agent plugins for options, crypto, and volatility."""

from omnitrader.agents.plugins.options_agent import OptionsAgent
from omnitrader.agents.plugins.crypto_agent import CryptoAgent
from omnitrader.agents.plugins.volatility_agent import VolatilityAgent

__all__ = ["OptionsAgent", "CryptoAgent", "VolatilityAgent"]
