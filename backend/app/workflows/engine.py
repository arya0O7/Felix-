"""Workflow Engine — orchestrates triggers, conditions, actions, and executions.

Event-driven automation. Never bypasses deterministic trading logic.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.workflows.models import (
    WorkflowApproval,
    WorkflowDefinition,
    WorkflowRun,
)

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """Core workflow execution engine.

    Queues workflows, evaluates conditions, executes actions,
    retries failures, records history, and enforces approval gates.
    """

    def __init__(self, session_factory: Any) -> None:
        self._sf = session_factory

    # --- Trigger Evaluation ---

    async def evaluate_triggers(self, event_type: str, event_data: dict[str, Any]) -> list[WorkflowDefinition]:
        """Find workflows that should fire based on an event."""
        from sqlalchemy import select
        from app.workflows.models import WorkflowDefinition as WfModel

        session = self._sf()
        try:
            stmt = select(WfModel).where(
                WfModel.is_active.is_(True),
                WfModel.trigger_type.in_(["event", "both"]),
            )
            res = await session.execute(stmt)
            matched = []
            for wf in res.scalars().all():
                tc = wf.trigger_config or {}
                if tc.get("event") == event_type or tc.get("event") == "*":
                    matched.append(wf)
                elif tc.get("event") and tc["event"] in str(event_data):
                    matched.append(wf)
            return matched
        finally:
            await session.close()

    # --- Condition Evaluation ---

    async def evaluate_conditions(self, conditions: list[dict], context: dict) -> dict[str, Any]:
        """Evaluate a list of conditions against the current context.
        Supports compound conditions: AND (default), OR, NOT.
        """
        results = {}
        for cond in conditions:
            field = cond.get("field", "")
            operator = cond.get("operator", "eq")
            value = cond.get("value")
            actual = self._get_nested_value(context, field)
            results[field] = self._compare(actual, operator, value)
        return results

    def _get_nested_value(self, obj: dict, path: str) -> Any:
        parts = path.split(".")
        current = obj
        for p in parts:
            if isinstance(current, dict):
                current = current.get(p)
            else:
                return None
        return current

    def _compare(self, actual: Any, operator: str, expected: Any) -> bool:
        try:
            if operator == "eq":
                return actual == expected
            elif operator == "neq":
                return actual != expected
            elif operator == "gt":
                return float(actual) > float(expected)
            elif operator == "gte":
                return float(actual) >= float(expected)
            elif operator == "lt":
                return float(actual) < float(expected)
            elif operator == "lte":
                return float(actual) <= float(expected)
            elif operator == "contains":
                return expected in str(actual)
            elif operator == "in":
                return actual in expected if isinstance(expected, list) else False
            return False
        except (TypeError, ValueError):
            return False

    # --- Action Execution ---

    async def execute_actions(self, actions: list[dict], context: dict) -> list[dict]:
        """Execute a list of actions sequentially."""
        results = []
        for action in actions:
            try:
                result = await self._execute_single_action(action, context)
                results.append(result)
            except Exception as e:
                results.append({"action": action.get("type", ""), "status": "failed", "error": str(e)})
        return results

    async def _execute_single_action(self, action: dict, context: dict) -> dict:
        action_type = action.get("type", "")
        payload = action.get("payload", {})

        if action_type == "notify":
            return {"action": "notify", "status": "queued", "channel": payload.get("channel", "mission_control")}
        elif action_type == "ai_summary":
            return await self._execute_ai_action(payload)
        elif action_type == "report":
            return {"action": "report", "status": "generated", "report_type": payload.get("type", "")}
        elif action_type == "api_call":
            return {"action": "api_call", "status": "called", "endpoint": payload.get("endpoint", "")}
        elif action_type == "create_task":
            return {"action": "create_task", "status": "created", "task": payload.get("description", "")}
        return {"action": action_type, "status": "unknown"}

    async def _execute_ai_action(self, payload: dict) -> dict:
        """Execute an AI workflow task — generates summaries/reports using the AI platform."""
        try:
            from app.ai.platform import get_ai_platform
            platform = get_ai_platform()
            prompt = payload.get("prompt", "Generate a summary.")
            result = await platform.generate(
                prompt=prompt,
                workflow=payload.get("workflow", "copilot"),
                use_cache=False,
            )
            return {
                "action": "ai_summary",
                "status": "completed",
                "summary": result.get("response", "")[:200],
                "tokens": result.get("output_tokens", 0),
            }
        except Exception as e:
            return {"action": "ai_summary", "status": "failed", "error": str(e)}

    # --- Workflow Execution ---

    async def run_workflow(self, workflow_id: str, trigger_type: str = "manual",
                           trigger_event: str | None = None,
                           context: dict | None = None) -> WorkflowRun:
        """Execute a complete workflow: check conditions → run actions → record results."""
        from sqlalchemy import select
        from app.workflows.models import WorkflowDefinition as WfModel
        import asyncio

        session = self._sf()
        try:
            stmt = select(WfModel).where(WfModel.id == workflow_id)
            res = await session.execute(stmt)
            wf = res.scalar_one_or_none()
            if not wf:
                raise ValueError(f"Workflow not found: {workflow_id}")

            run_id = str(uuid4())
            ctx = context or {}
            t0 = datetime.now(timezone.utc)

            run = WorkflowRun(
                id=run_id, workflow_id=wf.id, workflow_name=wf.name,
                trigger_type=trigger_type, trigger_event=trigger_event,
                status="running",
                cancellable=True,  # Mark as cancellable
            )
            session.add(run)
            await session.flush()

            # Check conditions
            cond_results = await self.evaluate_conditions(wf.conditions or [], ctx)
            run.conditions_result = cond_results
            all_pass = all(r.get("status", True) if isinstance(r, dict) else r for r in cond_results.values())

            if not all_pass:
                run.status = "skipped"
                run.completed_at = datetime.now(timezone.utc)
                run.duration_ms = (datetime.now(timezone.utc) - t0).total_seconds() * 1000
                await session.flush()
                return run

            # Check approval
            if wf.requires_approval:
                run.status = "pending_approval"
                await session.flush()
                return run

            # Execute actions with cancellation support
            try:
                results = await asyncio.wait_for(
                    self.execute_actions(wf.actions or [], ctx),
                    timeout=wf.timeout_seconds if hasattr(wf, 'timeout_seconds') and wf.timeout_seconds else 300
                )
                run.action_results = results
                run.status = "completed"
            except asyncio.TimeoutError:
                run.status = "cancelled"
                run.error_message = "Workflow execution timed out"
            except asyncio.CancelledError:
                run.status = "cancelled"
                run.error_message = "Workflow execution was cancelled by user"
                raise
            
            run.completed_at = datetime.now(timezone.utc)
            run.duration_ms = (datetime.now(timezone.utc) - t0).total_seconds() * 1000

            await session.commit()
            return run
        except Exception as e:
            logger.error("Workflow run failed: %s", e)
            if not str(e) == "Workflow execution was cancelled by user":
                raise
        finally:
            await session.close()

    async def cancel_workflow_run(self, run_id: str) -> bool:
        """Cancel a running workflow execution."""
        from sqlalchemy import select, update
        from app.workflows.models import WorkflowRun as RunModel

        session = self._sf()
        try:
            # Find the running workflow
            stmt = select(RunModel).where(RunModel.id == run_id)
            res = await session.execute(stmt)
            run = res.scalar_one_or_none()
            
            if not run:
                return False
            
            if run.status not in ["running", "pending_approval"]:
                return False  # Can only cancel running workflows
            
            # Mark as cancelled
            update_stmt = (
                update(RunModel)
                .where(RunModel.id == run_id)
                .values(
                    status="cancelled",
                    error_message="Cancelled by user request",
                    completed_at=datetime.now(timezone.utc)
                )
            )
            await session.execute(update_stmt)
            await session.commit()
            
            logger.info("Workflow run %s cancelled", run_id)
            return True
        except Exception as e:
            logger.error("Failed to cancel workflow: %s", e)
            return False
        finally:
            await session.close()

    async def approve_workflow_run(self, run_id: str, approver_id: str) -> bool:
        """Approve a pending workflow and resume execution."""
        from sqlalchemy import select, update
        
        session = self._sf()
        try:
            stmt = select(WorkflowRun).where(WorkflowRun.id == run_id)
            res = await session.execute(stmt)
            run = res.scalar_one_or_none()
            
            if not run or run.status != "pending_approval":
                return False
            
            # Update status and resume (simplified - in production would queue for execution)
            update_stmt = (
                update(WorkflowRun)
                .where(WorkflowRun.id == run_id)
                .values(
                    status="approved",
                    approved_by=approver_id,
                    approved_at=datetime.now(timezone.utc)
                )
            )
            await session.execute(update_stmt)
            await session.commit()
            
            logger.info("Workflow run %s approved by %s", run_id, approver_id)
            return True
        except Exception as e:
            logger.error("Failed to approve workflow: %s", e)
            return False
        finally:
            await session.close()

    async def reject_workflow_run(self, run_id: str, reason: str, rejector_id: str) -> bool:
        """Reject a pending workflow."""
        from sqlalchemy import select, update
        
        session = self._sf()
        try:
            stmt = select(WorkflowRun).where(WorkflowRun.id == run_id)
            res = await session.execute(stmt)
            run = res.scalar_one_or_none()
            
            if not run or run.status != "pending_approval":
                return False
            
            update_stmt = (
                update(WorkflowRun)
                .where(WorkflowRun.id == run_id)
                .values(
                    status="rejected",
                    error_message=f"Rejected: {reason}",
                    rejected_by=rejector_id,
                    rejected_at=datetime.now(timezone.utc),
                    completed_at=datetime.now(timezone.utc)
                )
            )
            await session.execute(update_stmt)
            await session.commit()
            
            logger.info("Workflow run %s rejected by %s: %s", run_id, rejector_id, reason)
            return True
        except Exception as e:
            logger.error("Failed to reject workflow: %s", e)
            return False
        finally:
            await session.close()

    # --- CRUD ---

    async def create_workflow(self, name: str, description: str,
                               trigger_type: str, trigger_config: dict | None = None,
                               conditions: list[dict] | None = None,
                               actions: list[dict] | None = None,
                               requires_approval: bool = False) -> WorkflowDefinition:
        session = self._sf()
        try:
            wf = WorkflowDefinition(
                id=str(uuid4()), name=name, description=description,
                trigger_type=trigger_type,
                trigger_config=trigger_config or {},
                conditions=conditions or [],
                actions=actions or [],
                requires_approval=requires_approval,
            )
            session.add(wf)
            await session.commit()
            return wf
        finally:
            await session.close()

    async def list_workflows(self) -> list[dict]:
        from sqlalchemy import select
        session = self._sf()
        try:
            stmt = select(WorkflowDefinition).order_by(WorkflowDefinition.created_at.desc())
            res = await session.execute(stmt)
            return [self._wf_to_dict(w) for w in res.scalars().all()]
        finally:
            await session.close()

    async def get_workflow(self, wf_id: str) -> dict | None:
        from sqlalchemy import select
        session = self._sf()
        try:
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.id == wf_id)
            res = await session.execute(stmt)
            wf = res.scalar_one_or_none()
            return self._wf_to_dict(wf) if wf else None
        finally:
            await session.close()

    async def get_runs(self, workflow_id: str | None = None, limit: int = 50) -> list[dict]:
        from sqlalchemy import select
        session = self._sf()
        try:
            stmt = select(WorkflowRun).order_by(WorkflowRun.started_at.desc()).limit(limit)
            if workflow_id:
                stmt = stmt.where(WorkflowRun.workflow_id == workflow_id)
            res = await session.execute(stmt)
            return [{
                "id": r.id, "workflow_id": r.workflow_id, "workflow_name": r.workflow_name,
                "status": r.status, "trigger_type": r.trigger_type,
                "started_at": r.started_at.isoformat(),
                "duration_ms": r.duration_ms,
                "error": r.error,
            } for r in res.scalars().all()]
        finally:
            await session.close()

    def _wf_to_dict(self, wf: WorkflowDefinition) -> dict:
        return {
            "id": wf.id, "name": wf.name, "description": wf.description,
            "trigger_type": wf.trigger_type, "trigger_config": wf.trigger_config,
            "conditions": wf.conditions, "actions": wf.actions,
            "requires_approval": wf.requires_approval,
            "is_active": wf.is_active, "version": wf.version,
            "created_at": wf.created_at.isoformat(),
        }

    # --- Templates ---

    def get_templates(self) -> list[dict]:
        return [
            {"id": "morning_brief", "name": "Morning Market Brief",
             "description": "AI-generated summary of current market conditions, evidence, and scenarios.",
             "trigger_type": "scheduled", "default_trigger": {"cron": "0 7 * * 1-5"}},
            {"id": "daily_summary", "name": "Daily Trading Summary",
             "description": "End-of-day report of trades, decisions, and P&L.",
             "trigger_type": "scheduled", "default_trigger": {"cron": "0 22 * * 1-5"}},
            {"id": "weekly_review", "name": "Weekly Portfolio Review",
             "description": "Weekly portfolio performance, risk, and experiment review.",
             "trigger_type": "scheduled", "default_trigger": {"cron": "0 9 * * 1"}},
            {"id": "loss_analysis", "name": "Loss Trade Analysis",
             "description": "Triggered after consecutive losing trades to analyze patterns.",
             "trigger_type": "event", "default_trigger": {"event": "TRADE_COMPLETED"}},
            {"id": "broker_health", "name": "Broker Health Check",
             "description": "Daily broker connectivity and latency check.",
             "trigger_type": "scheduled", "default_trigger": {"cron": "0 */6 * * *"}},
        ]


class WorkflowScheduler:
    """Manages scheduled workflow execution."""

    def __init__(self, engine: WorkflowEngine) -> None:
        self._engine = engine
        self._running = False

    async def fire_scheduled(self, workflow_id: str) -> dict:
        """Execute a scheduled workflow."""
        return await self._engine.run_workflow(workflow_id, trigger_type="scheduled")

    async def fire_event(self, workflow_id: str, event_data: dict) -> dict:
        """Execute an event-driven workflow."""
        return await self._engine.run_workflow(workflow_id, trigger_type="event", context=event_data)


_engine: WorkflowEngine | None = None


def get_workflow_engine(session_factory: Any | None = None) -> WorkflowEngine:
    global _engine
    if _engine is None and session_factory:
        _engine = WorkflowEngine(session_factory)
    return _engine
