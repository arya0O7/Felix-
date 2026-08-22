"""Confluence Engine Data Contracts Placeholder."""
from pydantic import BaseModel, ConfigDict


class ConfluenceScore(BaseModel):
    """Placeholder for confluence contracts."""
    model_config = ConfigDict(frozen=True)
    symbol: str
    timeframe: str
