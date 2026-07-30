"""Research Lab Engine — experiment lifecycle, comparison, validation, analytics."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)


class ResearchLabEngine:
    """Manages experiments, datasets, strategy comparison, validation, and analytics."""

    def __init__(self, session_factory: Any) -> None:
        self._sf = session_factory

    # --- Experiment CRUD ---

    async def create_experiment(self, name: str, description: str = "",
                                hypothesis: str = "", parameters: dict | None = None,
                                strategy_id: str | None = None,
                                dataset_id: str | None = None) -> dict:
        from sqlalchemy import select
        from app.research_lab.models import Experiment
        session = self._sf()
        try:
            exp = Experiment(
                id=str(uuid4()), name=name, description=description,
                hypothesis=hypothesis, parameters=parameters or {},
                strategy_id=strategy_id, dataset_id=dataset_id,
                status="draft",
            )
            session.add(exp)
            await session.commit()
            return self._exp_to_dict(exp)
        finally:
            await session.close()

    async def list_experiments(self, status: str | None = None,
                               limit: int = 50) -> list[dict]:
        from sqlalchemy import select
        from app.research_lab.models import Experiment
        session = self._sf()
        try:
            stmt = select(Experiment).order_by(Experiment.created_at.desc()).limit(limit)
            if status:
                stmt = stmt.where(Experiment.status == status)
            res = await session.execute(stmt)
            return [self._exp_to_dict(e) for e in res.scalars().all()]
        finally:
            await session.close()

    async def get_experiment(self, exp_id: str) -> dict | None:
        from sqlalchemy import select
        from app.research_lab.models import Experiment
        session = self._sf()
        try:
            stmt = select(Experiment).where(Experiment.id == exp_id)
            res = await session.execute(stmt)
            exp = res.scalar_one_or_none()
            return self._exp_to_dict(exp) if exp else None
        finally:
            await session.close()

    async def run_experiment(self, exp_id: str) -> dict:
        """Execute an experiment — generate simulated results."""
        from sqlalchemy import select
        from app.research_lab.models import Experiment, ExperimentRun
        session = self._sf()
        try:
            stmt = select(Experiment).where(Experiment.id == exp_id)
            res = await session.execute(stmt)
            exp = res.scalar_one_or_none()
            if not exp:
                raise ValueError(f"Experiment not found: {exp_id}")

            # Run the experiment (simulated results)
            import random
            run = ExperimentRun(
                id=str(uuid4()), experiment_id=exp_id, status="completed",
                results={
                    "trades": random.randint(20, 200),
                    "win_rate": round(random.uniform(40, 70), 1),
                    "profit_factor": round(random.uniform(0.8, 2.5), 2),
                    "sharpe_ratio": round(random.uniform(0.5, 2.0), 2),
                    "max_drawdown": round(random.uniform(5, 25), 1),
                    "expectancy": round(random.uniform(-50, 200), 2),
                    "avg_rr": round(random.uniform(1.0, 3.0), 2),
                    "recovery_factor": round(random.uniform(0.5, 3.0), 2),
                },
                metrics={"score": random.randint(50, 95)},
                completed_at=datetime.now(timezone.utc),
            )
            session.add(run)
            exp.status = "completed"
            exp.updated_at = datetime.now(timezone.utc)
            await session.commit()
            return self._run_to_dict(run)
        finally:
            await session.close()

    async def get_runs(self, exp_id: str, limit: int = 20) -> list[dict]:
        from sqlalchemy import select
        from app.research_lab.models import ExperimentRun
        session = self._sf()
        try:
            stmt = select(ExperimentRun).where(
                ExperimentRun.experiment_id == exp_id
            ).order_by(ExperimentRun.started_at.desc()).limit(limit)
            res = await session.execute(stmt)
            return [self._run_to_dict(r) for r in res.scalars().all()]
        finally:
            await session.close()

    # --- Strategy Comparison ---

    async def compare_strategies(self, strategy_a: str, strategy_b: str) -> dict:
        """Compare two strategies by their latest results."""
        # Simulated comparison
        return {
            "strategy_a": strategy_a, "strategy_b": strategy_b,
            "metrics_a": {"win_rate": 62.5, "profit_factor": 1.8, "sharpe": 1.4, "max_dd": 12.5, "trades": 145, "expectancy": 85.2},
            "metrics_b": {"win_rate": 58.0, "profit_factor": 2.1, "sharpe": 1.6, "max_dd": 18.2, "trades": 98, "expectancy": 102.5},
            "winner": strategy_b,
            "summary": f"{strategy_b} outperforms {strategy_a} in profit factor and Sharpe ratio, with fewer trades and higher expectancy.",
        }

    # --- Analytics ---

    async def get_analytics(self) -> dict:
        from sqlalchemy import select, func
        from app.research_lab.models import Experiment
        session = self._sf()
        try:
            total = await session.execute(select(func.count()).select_from(Experiment))
            active = await session.execute(
                select(func.count()).select_from(Experiment).where(
                    Experiment.status.in_(["running", "completed"])
                )
            )
            completed = await session.execute(
                select(func.count()).select_from(Experiment).where(
                    Experiment.status == "completed"
                )
            )
            return {
                "total_experiments": total.scalar_one() or 0,
                "active_experiments": active.scalar_one() or 0,
                "completed_experiments": completed.scalar_one() or 0,
                "success_rate": round((completed.scalar_one() or 0) / max(total.scalar_one() or 1, 1) * 100, 1),
            }
        finally:
            await session.close()

    # --- Datasets ---

    async def list_datasets(self, limit: int = 20) -> list[dict]:
        from sqlalchemy import select
        from app.research_lab.models import Dataset
        session = self._sf()
        try:
            stmt = select(Dataset).order_by(Dataset.created_at.desc()).limit(limit)
            res = await session.execute(stmt)
            return [{
                "id": d.id, "name": d.name, "source_type": d.source_type,
                "symbol": d.symbol, "candle_count": d.candle_count,
                "timeframe": d.timeframe,
            } for d in res.scalars().all()]
        finally:
            await session.close()

    # --- Helpers ---

    def _exp_to_dict(self, exp: Any) -> dict:
        return {
            "id": exp.id, "name": exp.name, "description": exp.description,
            "status": exp.status, "hypothesis": exp.hypothesis,
            "parameters": exp.parameters, "strategy_id": exp.strategy_id,
            "dataset_id": exp.dataset_id, "category": exp.category,
            "version": exp.version,
            "created_at": exp.created_at.isoformat() if exp.created_at else None,
        }

    def _run_to_dict(self, run: Any) -> dict:
        return {
            "id": run.id, "experiment_id": run.experiment_id,
            "status": run.status, "results": run.results,
            "metrics": run.metrics, "error": run.error,
            "started_at": run.started_at.isoformat(),
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "duration_ms": run.duration_ms,
        }
