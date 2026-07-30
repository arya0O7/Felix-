"""Execution Safety & Fault Tolerance Guard."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ExecutionSafetyGuard:
    """Implements retry policies, circuit breakers, and dead-letter failure tracking."""

    def __init__(self, max_retries: int = 3, failure_threshold: int = 5) -> None:
        self.max_retries = max_retries
        self.failure_threshold = failure_threshold
        self.consecutive_failures = 0
        self.circuit_open = False
        self.dead_letter_queue: list[dict[str, Any]] = []

    def can_execute(self) -> bool:
        """Check if circuit breaker allows order execution."""
        return not self.circuit_open

    def record_success(self) -> None:
        """Record successful execution and reset failure count."""
        self.consecutive_failures = 0

    def record_failure(self, order_id: str, error: Exception | str) -> None:
        """Record failure, trigger circuit breaker if threshold breached, or append to dead-letter queue."""
        self.consecutive_failures += 1
        err_msg = str(error)

        self.dead_letter_queue.append({
            "order_id": order_id,
            "error": err_msg,
            "failure_count": self.consecutive_failures,
        })

        if self.consecutive_failures >= self.failure_threshold:
            self.circuit_open = True
            logger.error("Circuit breaker OPENED for Execution Engine after %d failures!", self.consecutive_failures)

    def reset_circuit(self) -> None:
        """Manually reset circuit breaker."""
        self.circuit_open = False
        self.consecutive_failures = 0
        logger.info("Circuit breaker reset to CLOSED.")
