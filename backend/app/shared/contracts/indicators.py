"""Indicators Engine Data Contracts Placeholder."""
from pydantic import BaseModel, ConfigDict


class IndicatorValue(BaseModel):
    """Placeholder for indicator value contracts."""
    model_config = ConfigDict(frozen=True)
    symbol: str
    timeframe: str
