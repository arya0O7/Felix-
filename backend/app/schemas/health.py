"""Pydantic schemas for the health check endpoint."""

from pydantic import BaseModel


class HealthCheck(BaseModel):
    """Health check response schema."""

    status: str = "healthy"
    version: str
    services: dict[str, str] = {}
