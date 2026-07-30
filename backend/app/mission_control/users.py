"""User Manager & RBAC for Phase 16 Mission Control."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.mission_control import UserItem, UserRole

logger = logging.getLogger(__name__)


class UserManager:
    """Manages user profiles and enforces role-based access control (RBAC)."""

    def __init__(self) -> None:
        self._users: dict[str, UserItem] = {
            "u1": UserItem(user_id="u1", username="admin", email="admin@hermesx.com", role=UserRole.ADMINISTRATOR),
            "u2": UserItem(user_id="u2", username="operator1", email="op1@hermesx.com", role=UserRole.OPERATOR),
            "u3": UserItem(user_id="u3", username="analyst1", email="analyst1@hermesx.com", role=UserRole.ANALYST),
            "u4": UserItem(user_id="u4", username="viewer1", email="viewer1@hermesx.com", role=UserRole.VIEWER),
        }

    def list_users(self) -> list[UserItem]:
        """List system user accounts."""
        return list(self._users.values())

    def check_permission(self, role: UserRole | str, required_action: str) -> bool:
        """Check if role has permission for action."""
        role_str = role.value if hasattr(role, "value") else str(role)

        if role_str == UserRole.ADMINISTRATOR.value:
            return True
        if role_str == UserRole.OPERATOR.value:
            return required_action in ("view", "execute", "acknowledge_alert", "toggle_flag")
        if role_str == UserRole.ANALYST.value:
            return required_action in ("view", "export_report")
        if role_str == UserRole.VIEWER.value:
            return required_action == "view"

        return False
