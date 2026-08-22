"""Real authentication: user credentials and refresh sessions.

Revision ID: 003_auth_users
Revises: 002_align_models
Create Date: 2026-08-22

Adds credential support to ``system_users`` (bcrypt password hash plus
optional per-user permission overrides) and creates the refresh-token session
table used for rotation/revocation. Only SHA-256 hashes of refresh tokens are
stored.
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers
revision = "003_auth_users"
down_revision = "002_align_models"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_users",
        sa.Column("password_hash", sa.String(256), nullable=True),
    )
    op.add_column(
        "system_users",
        sa.Column("permissions_json", sa.JSON(), nullable=True),
    )
    op.create_table(
        "auth_refresh_sessions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False, index=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True, index=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("auth_refresh_sessions")
    op.drop_column("system_users", "permissions_json")
    op.drop_column("system_users", "password_hash")
