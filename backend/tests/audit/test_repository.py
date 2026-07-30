"""Tests for AuditRepository."""

import pytest

from app.audit.engine import AuditEngine
from app.audit.repository import AuditRepository


@pytest.mark.asyncio
async def test_audit_repository_memory_fallback():
    repo = AuditRepository(session=None)
    engine = AuditEngine()

    record = engine.create_audit_record(decision_id="dec-repo-1", symbol="EURUSD")
    await repo.save_audit_record(record)

    fetched = await repo.get_audit_by_decision_id("dec-repo-1")
    assert fetched is not None
    assert fetched.decision_id == "dec-repo-1"
    assert fetched.reproducible is True

    listed = await repo.list_audit_records()
    assert len(listed) == 1
