"""Risk Policy Engine."""

from app.shared.contracts.risk import RiskPolicyConfig


class RiskPolicyEngine:
    """Manages and provides risk policy configuration."""
    
    def __init__(self, repository=None):
        self.repository = repository
        self._cache = None
        
    async def get_active_policy(self) -> RiskPolicyConfig:
        """Get the currently active risk policy."""
        if self.repository:
            # Try to load from database
            policy = await self.repository.get_active_policy()
            if policy:
                return policy
                
        # Return default hardcoded policy if no DB or not found
        return RiskPolicyConfig()
