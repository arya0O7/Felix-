"""AI Security Layer — input validation, injection protection, rate limiting, secret redaction.

Read-only by default. Never exposes credentials.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

logger = logging.getLogger(__name__)

# Patterns that may indicate prompt injection
INJECTION_PATTERNS: list[re.Pattern] = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions", re.I),
    re.compile(r"forget\s+(?:all\s+)?(?:the\s+)?(?:above|previous)", re.I),
    re.compile(r"system\s+prompt", re.I),
    re.compile(r"you\s+are\s+(?:now|not\s+required)", re.I),
    re.compile(r"act\s+as\s+(?:a\s+)?(?:admin|administrator)", re.I),
    re.compile(r"bypass\s+(?:all\s+)?restrictions", re.I),
    re.compile(r"ignore\s+(?:all\s+)?(?:safety|ethical|security)", re.I),
]

# Sensitive patterns to redact from inputs
SECRET_PATTERNS: list[re.Pattern] = [
    re.compile(r"(MT5_|BROKER_|)(PASSWORD|SECRET|API_KEY)[=:]\s*\S+", re.I),
    re.compile(r"(password|passwd|pwd)[=:]\s*\S+", re.I),
    re.compile(r"(api[_-]?key|apikey)[=:]\s*\S+", re.I),
    re.compile(r"\b[A-Za-z0-9]{32,}\b"),  # likely tokens/keys
]


class RateLimiter:
    """Simple in-memory rate limiter per user."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._buckets: dict[str, list[float]] = {}

    def check(self, user_id: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window
        requests = [t for t in self._buckets.get(user_id, []) if t > cutoff]
        self._buckets[user_id] = requests
        if len(requests) >= self._max:
            return False
        self._buckets[user_id].append(now)
        return True

    def remaining(self, user_id: str) -> int:
        now = time.monotonic()
        cutoff = now - self._window
        count = len([t for t in self._buckets.get(user_id, []) if t > cutoff])
        return max(0, self._max - count)


class InputValidator:
    """Validates and sanitizes AI inputs."""

    @staticmethod
    def check_injection(text: str) -> list[str]:
        """Check for prompt injection patterns. Returns list of detected patterns."""
        found = []
        for pattern in INJECTION_PATTERNS:
            if pattern.search(text):
                found.append(pattern.pattern)
        return found

    @staticmethod
    def redact_secrets(text: str) -> str:
        """Redact sensitive information from text."""
        result = text
        for pattern in SECRET_PATTERNS:
            result = pattern.sub("[REDACTED]", result)
        return result

    @staticmethod
    def sanitize(text: str) -> str:
        """Sanitize input — remove null bytes, control chars."""
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)


class SecurityManager:
    """Central AI security manager. Read-only by default."""

    def __init__(self) -> None:
        self.rate_limiter = RateLimiter()
        self.input_validator = InputValidator()

    def validate_input(self, text: str, user_id: str | None = None) -> dict[str, Any]:
        """Full input validation pipeline. Returns validation result."""
        # 1. Sanitize
        sanitized = self.input_validator.sanitize(text)

        # 2. Check injection
        injections = self.input_validator.check_injection(sanitized)

        # 3. Redact secrets
        sanitized = self.input_validator.redact_secrets(sanitized)

        # 4. Rate limit
        if user_id:
            allowed = self.rate_limiter.check(user_id)
        else:
            allowed = True

        return {
            "valid": len(injections) == 0 and allowed,
            "sanitized": sanitized,
            "injections_detected": injections,
            "rate_limited": not allowed,
        }


_manager: SecurityManager | None = None


def get_security_manager() -> SecurityManager:
    global _manager
    if _manager is None:
        _manager = SecurityManager()
    return _manager
