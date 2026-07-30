"""Execution Cost Models: Spread, Commission, and Quadratic Market Impact."""

from pydantic import BaseModel, ConfigDict, Field


class CostModel(BaseModel):
    """Configurable cost model per instrument liquidity profile."""

    model_config = ConfigDict(frozen=True)

    spread_pct: float = Field(default=0.0001, ge=0.0, description="Bid/Ask spread percentage")
    commission_per_order: float = Field(default=0.0, ge=0.0, description="Fixed commission per trade USD")
    commission_pct: float = Field(default=0.0001, ge=0.0, description="Percentage commission on trade volume")
    market_impact_gamma: float = Field(default=0.1, ge=0.0, description="Volume impact multiplier gamma")

    def calculate_costs(
        self, side: str, price: float, quantity: float, bar_volume: float, bar_std: float = 0.001
    ) -> tuple[float, float, float]:
        """Calculate (fill_price, commission, slippage).

        Returns:
            fill_price: Price adjusted for half-spread and quadratic market impact slippage.
            commission: Total fee charged.
            slippage: Total price offset from nominal order price.
        """
        half_spread = price * (self.spread_pct / 2.0)
        vol_ratio = (quantity / bar_volume) if bar_volume > 0 else 0.01
        market_impact = self.market_impact_gamma * (vol_ratio ** 2) * bar_std * price

        slippage = half_spread + market_impact
        fill_price = price + slippage if side == "BUY" else price - slippage

        commission = self.commission_per_order + (quantity * price * self.commission_pct)
        return fill_price, commission, slippage
