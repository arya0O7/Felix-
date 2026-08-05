"""Application configuration using Pydantic Settings.

All configuration is loaded from environment variables with sensible defaults
for local development. Production values should be injected via Docker
environment variables or a secrets manager.

Architectural decision: We use pydantic-settings (BaseSettings) so that
configuration is validated at startup and type-safe throughout the app.
"""

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="HERMES_",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "Hermes X"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    # --- Authentication ---
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)
    auth_required: bool = True

    # --- External Data Providers ---
    coinmarketcap_api_key: str | None = None
    cmc_api_key: str | None = None
    twelvedata_api_key: str | None = None

    # --- PostgreSQL ---
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str
    postgres_password: str
    postgres_db: str

    @property
    def database_url(self) -> str:
        """Construct async database URL for SQLAlchemy."""
        self.validate_security()
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        """Construct synchronous database URL for Alembic migrations."""
        self.validate_security()
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # --- Redis ---
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str | None = None

    @property
    def redis_url(self) -> str:
        """Construct Redis connection URL."""
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # --- CORS ---
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- Logging ---
    log_level: str = "INFO"

    # --- Audit Settings ---
    audit_log_file: str = "audit.log"
    audit_signing_key: str | None = None

    # --- Rate Limiting ---
    rate_limit_default: int = 100  # requests per minute
    rate_limit_authenticated: int = 500
    rate_limit_admin: int = 1000

    def validate_security(self) -> None:
        """Reject missing or unsafe credentials before the app starts."""
        missing = [
            name
            for name, value in {
                "HERMES_JWT_SECRET": self.jwt_secret,
                "HERMES_POSTGRES_USER": self.postgres_user,
                "HERMES_POSTGRES_PASSWORD": self.postgres_password,
                "HERMES_POSTGRES_DB": self.postgres_db,
            }.items()
            if not value
        ]
        if missing:
            raise ValueError(f"Required environment variables missing: {', '.join(missing)}")

        weak_values = {
            "hermes-development-secret-change-me",
            "hermes_secret",
            "change_me_in_production",
        }
        if len(self.jwt_secret) < 32 or self.jwt_secret.lower() in weak_values:
            raise ValueError("HERMES_JWT_SECRET must be a strong secret of at least 32 characters")
        if self.postgres_password.lower() in weak_values:
            raise ValueError("HERMES_POSTGRES_PASSWORD must not use a default value")
        
        # Initialize audit logger with signing key if provided
        if self.audit_signing_key:
            from backend.app.core.audit import get_audit_logger
            audit_logger = get_audit_logger()
            audit_logger.set_signing_key(self.audit_signing_key)

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.environment.lower() in {"production", "prod"}:
            self.validate_security()
        return self


@lru_cache
def get_settings() -> Settings:
    """Cached singleton for application settings.

    Using lru_cache ensures settings are only parsed once per process,
    which is important for performance and consistency.
    """
    return Settings()
