"""Digital Twin Repository.

Database persistence layer for Digital Twin simulation runs and twin reports.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.digital_twin import DigitalTwinReportModel, DigitalTwinRunModel
from app.shared.contracts.digital_twin import FailureAnalysis, TwinMetrics, TwinReport

logger = logging.getLogger(__name__)


class DigitalTwinRepository:
    """Async database repository for digital twin reports and simulation history."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_reports: dict[str, TwinReport] = {}

    async def save_report(self, report: TwinReport) -> TwinReport:
        """Persist or update a twin report object."""
        self._memory_reports[report.report_id] = report

        if self.session:
            try:
                rec_str = (
                    report.approval_recommendation.value
                    if hasattr(report.approval_recommendation, "value")
                    else str(report.approval_recommendation)
                )

                db_model = DigitalTwinReportModel(
                    report_id=report.report_id,
                    strategy_id=report.strategy_id,
                    run_id=report.report_id,  # Linked run ID
                    simulations=report.simulations,
                    expected_return=report.expected_return,
                    expected_drawdown=report.expected_drawdown,
                    worst_drawdown=report.worst_drawdown,
                    expected_win_rate=report.expected_win_rate,
                    profit_factor=report.profit_factor,
                    robustness=report.robustness,
                    approval_recommendation=rec_str,
                    warnings_json=report.warnings,
                    metrics_json=report.metrics.model_dump() if report.metrics else None,
                    failure_analysis_json=(
                        report.failure_analysis.model_dump() if report.failure_analysis else None
                    ),
                    created_at=report.created_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to persist digital twin report in DB (memory fallback): %s", err)

        return report

    async def get_report(self, report_id: str) -> TwinReport | None:
        """Fetch a report by ID."""
        if report_id in self._memory_reports:
            return self._memory_reports[report_id]

        if self.session:
            try:
                stmt = select(DigitalTwinReportModel).where(DigitalTwinReportModel.report_id == report_id)
                res = await self.session.execute(stmt)
                m = res.scalar_one_or_none()
                if m:
                    return self._model_to_contract(m)
            except Exception as err:
                logger.warning("Failed to fetch digital twin report from DB (memory fallback): %s", err)

        return None

    async def get_latest_report(self, strategy_id: str | None = None) -> TwinReport | None:
        """Fetch the most recent twin report."""
        if self._memory_reports:
            reports = list(self._memory_reports.values())
            if strategy_id:
                reports = [r for r in reports if r.strategy_id == strategy_id]
            if reports:
                return sorted(reports, key=lambda r: r.created_at, reverse=True)[0]

        if self.session:
            try:
                stmt = select(DigitalTwinReportModel)
                if strategy_id:
                    stmt = stmt.where(DigitalTwinReportModel.strategy_id == strategy_id)
                stmt = stmt.order_by(DigitalTwinReportModel.created_at.desc()).limit(1)
                res = await self.session.execute(stmt)
                m = res.scalar_one_or_none()
                if m:
                    return self._model_to_contract(m)
            except Exception as err:
                logger.warning("Failed to fetch latest report from DB: %s", err)

        return None

    async def list_reports(
        self,
        strategy_id: str | None = None,
        recommendation: str | None = None,
        limit: int = 100,
    ) -> list[TwinReport]:
        """List historical twin reports with optional filtering."""
        results = list(self._memory_reports.values())

        if strategy_id:
            results = [r for r in results if r.strategy_id == strategy_id]
        if recommendation:
            results = [
                r
                for r in results
                if (
                    r.approval_recommendation.value
                    if hasattr(r.approval_recommendation, "value")
                    else str(r.approval_recommendation)
                )
                == recommendation
            ]

        if self.session:
            try:
                stmt = select(DigitalTwinReportModel)
                if strategy_id:
                    stmt = stmt.where(DigitalTwinReportModel.strategy_id == strategy_id)
                if recommendation:
                    stmt = stmt.where(DigitalTwinReportModel.approval_recommendation == recommendation)

                stmt = stmt.order_by(DigitalTwinReportModel.created_at.desc()).limit(limit)
                res = await self.session.execute(stmt)

                for m in res.scalars().all():
                    if m.report_id not in self._memory_reports:
                        results.append(self._model_to_contract(m))
            except Exception as err:
                logger.warning("DB list_reports query failed (memory fallback): %s", err)

        return sorted(results, key=lambda r: r.created_at, reverse=True)[:limit]

    @staticmethod
    def _model_to_contract(m: DigitalTwinReportModel) -> TwinReport:
        metrics = TwinMetrics(**m.metrics_json) if m.metrics_json else None
        fa = FailureAnalysis(**m.failure_analysis_json) if m.failure_analysis_json else None

        return TwinReport(
            report_id=m.report_id,
            strategy_id=m.strategy_id,
            simulations=m.simulations,
            expected_return=m.expected_return,
            expected_drawdown=m.expected_drawdown,
            worst_drawdown=m.worst_drawdown,
            expected_win_rate=m.expected_win_rate,
            profit_factor=m.profit_factor,
            robustness=m.robustness,
            approval_recommendation=m.approval_recommendation,
            warnings=m.warnings_json or [],
            metrics=metrics,
            failure_analysis=fa,
            created_at=m.created_at,
        )
