"""Unit tests for UserManager and RBAC."""

import pytest

from app.shared.contracts.mission_control import UserRole
from app.mission_control.users import UserManager


def test_user_rbac_permissions():
    um = UserManager()

    users = um.list_users()
    assert len(users) >= 4

    # Admin has all permissions
    assert um.check_permission(UserRole.ADMINISTRATOR, "rollback_config") is True

    # Operator can acknowledge alerts but not modify users
    assert um.check_permission(UserRole.OPERATOR, "acknowledge_alert") is True
    assert um.check_permission(UserRole.OPERATOR, "create_user") is False

    # Viewer can only view
    assert um.check_permission(UserRole.VIEWER, "view") is True
    assert um.check_permission(UserRole.VIEWER, "execute") is False
