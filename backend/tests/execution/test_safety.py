"""Unit tests for ExecutionSafetyGuard."""

import pytest

from app.execution.safety import ExecutionSafetyGuard


def test_circuit_breaker_and_dead_letter():
    guard = ExecutionSafetyGuard(max_retries=3, failure_threshold=2)

    assert guard.can_execute() is True

    guard.record_failure("o1", "Connection refused")
    assert guard.can_execute() is True

    guard.record_failure("o2", "Broker timeout")
    assert guard.can_execute() is False  # Threshold reached -> Circuit OPEN

    assert len(guard.dead_letter_queue) == 2

    guard.reset_circuit()
    assert guard.can_execute() is True
