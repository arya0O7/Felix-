"""
OmniTrader Custom Exceptions — Domain-specific error hierarchy.
"""


class OmniTraderError(Exception):
    """Base exception for all OmniTrader errors."""
    pass


# ── Data Layer ───────────────────────────────────────────────────────

class DataFetchError(OmniTraderError):
    """Failed to fetch market data from any source."""
    pass


class DataStaleError(OmniTraderError):
    """Data is older than acceptable freshness threshold."""
    pass


class DataNormalizationError(OmniTraderError):
    """Failed to normalize raw data into standard format."""
    pass


# ── LLM / Agent Layer ───────────────────────────────────────────────

class LLMProviderError(OmniTraderError):
    """LLM API call failed after all retries."""
    pass


class LLMBudgetExceeded(OmniTraderError):
    """Daily LLM spend budget has been exhausted."""
    pass


class AgentExecutionError(OmniTraderError):
    """An agent failed during analysis."""
    pass


class AgentTimeoutError(OmniTraderError):
    """An agent did not respond within the timeout window."""
    pass


# ── Policy / Risk Layer ─────────────────────────────────────────────

class PolicyViolation(OmniTraderError):
    """Trade signal was rejected by the policy engine."""
    def __init__(self, rule_name: str, reason: str):
        self.rule_name = rule_name
        self.reason = reason
        super().__init__(f"Policy '{rule_name}' violated: {reason}")


class RiskLimitBreached(OmniTraderError):
    """Position or portfolio risk limit exceeded."""
    pass


# ── Execution Layer ──────────────────────────────────────────────────

class OrderError(OmniTraderError):
    """Base for order-related errors."""
    pass


class OrderRejected(OrderError):
    """Order was rejected by broker or internal checks."""
    pass


class InsufficientFunds(OrderError):
    """Not enough capital to execute the order."""
    pass


class BrokerConnectionError(OmniTraderError):
    """Cannot connect to the broker API."""
    pass


# ── Configuration ────────────────────────────────────────────────────

class ConfigurationError(OmniTraderError):
    """Invalid or missing configuration."""
    pass


class RegistryError(OmniTraderError):
    """Agent or strategy registry operation failed."""
    pass
