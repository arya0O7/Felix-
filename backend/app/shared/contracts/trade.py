"""Trade Engine Data Contracts Placeholder."""
from pydantic import BaseModel, ConfigDict


class TradeOrder(BaseModel):
    """Placeholder for trade order contracts."""
    model_config = ConfigDict(frozen=True)
    symbol: str
    action: str
