"""AI Permissions — role-based access control for AI operations."""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class AIRole(str, Enum):
    GUEST = "guest"        # Can ask questions
    TRADER = "trader"      # Can view trades, portfolio, risk
    RESEARCHER = "researcher"  # Can launch experiments, view research
    ADMIN = "admin"        # Can view infra, config, all subsystems


ROLE_PERMISSIONS: dict[AIRole, set[str]] = {
    AIRole.GUEST: {
        "read:market", "read:evidence",
    },
    AIRole.TRADER: {
        "read:market", "read:evidence", "read:trades", "read:portfolio",
        "read:risk", "read:decisions", "read:strategies", "read:audit",
        "search:knowledge_graph",
    },
    AIRole.RESEARCHER: {
        "read:market", "read:evidence", "read:trades", "read:portfolio",
        "read:risk", "read:decisions", "read:strategies", "read:audit",
        "read:research", "write:experiments", "read:replay",
        "search:knowledge_graph",
    },
    AIRole.ADMIN: {
        "read:market", "read:evidence", "read:trades", "read:portfolio",
        "read:risk", "read:decisions", "read:strategies", "read:audit",
        "read:research", "write:experiments", "read:replay",
        "read:system", "read:config", "read:metrics", "read:broker",
        "search:knowledge_graph",
        "read:permissions", "manage:ai",
    },
}

# Deny list — AI can never do these regardless of role
DENY_LIST: set[str] = {
    "write:trades", "execute:orders", "modify:config",
    "override:risk", "place:orders", "cancel:broker_orders",
}


class PermissionManager:
    """Enforces role-based access control for AI operations.

    Nobody can bypass the Risk Committee or place trades.
    """

    def __init__(self) -> None:
        self._user_roles: dict[str, AIRole] = {}

    def set_role(self, user_id: str, role: AIRole) -> None:
        self._user_roles[user_id] = role

    def get_role(self, user_id: str) -> AIRole:
        return self._user_roles.get(user_id, AIRole.GUEST)

    def has_permission(self, user_id: str, permission: str) -> bool:
        """Check if a user has a specific permission."""
        if permission in DENY_LIST:
            return False
        role = self.get_role(user_id)
        return permission in ROLE_PERMISSIONS.get(role, set())

    def can_use_tool(self, user_id: str, tool_permissions: list[str]) -> bool:
        """Check if a user can use a tool with given permissions."""
        if not tool_permissions:
            return True
        return all(self.has_permission(user_id, p) for p in tool_permissions)

    def get_available_permissions(self, user_id: str) -> list[str]:
        role = self.get_role(user_id)
        return sorted(ROLE_PERMISSIONS.get(role, set()))


_pm: PermissionManager | None = None


def get_permission_manager() -> PermissionManager:
    global _pm
    if _pm is None:
        _pm = PermissionManager()
    return _pm
