"""Tests for Evidence Extractors."""

from datetime import datetime, timezone

from app.evidence.extractors.context_extractor import ContextEvidenceExtractor
from app.evidence.extractors.smart_money_extractor import SmartMoneyEvidenceExtractor
from app.evidence.extractors.structure_extractor import StructureEvidenceExtractor
from app.shared.contracts.context import (
    ContextEfficiency,
    MarketContextResponse,
    MarketContextSummary,
    ParticipationMetrics,
    RegimeClassification,
    SessionAnalysis,
    TrendQuality,
    VolatilityMetrics,
)
from app.shared.contracts.smart_money import OrderBlock, SmartMoneyResponse
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


class TestExtractors:
    def test_structure_extractor(self):
        extractor = StructureEvidenceExtractor()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        bos = BOSResult(detected=True, direction="Bullish", price=1990.0, timestamp=ts)
        struct = StructureAnalysis(
            symbol="XAUUSD",
            timeframe="M15",
            trend="Strong Bullish",
            confidence=90,
            swings=[],
            major_structure=MajorStructureFlags(hh=True, hl=True),
            bos=bos,
            choch=CHoCHResult(detected=False),
            timestamp=ts,
        )

        items = extractor.extract_evidence(struct)
        assert len(items) == 2
        assert any(i.name == "Strong Bullish Trend Alignment" for i in items)

    def test_smart_money_extractor(self):
        extractor = SmartMoneyEvidenceExtractor()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        ob = OrderBlock(
            id="ob1",
            symbol="XAUUSD",
            timeframe="M15",
            type="Bullish",
            price_top=2000.0,
            price_bottom=1990.0,
            creation_timestamp=ts,
            freshness="Fresh",
        )

        sm = SmartMoneyResponse(
            symbol="XAUUSD",
            timeframe="M15",
            liquidity={"buy_side": [], "sell_side": [], "latest_sweep": None},
            order_blocks=[ob],
            fair_value_gaps=[],
            supply_demand=[],
            premium_discount={
                "symbol": "XAUUSD",
                "timeframe": "M15",
                "range_high": 2000.0,
                "range_low": 1000.0,
                "equilibrium": 1500.0,
                "zone": "Discount",
                "percentage": 25.0,
            },  # type: ignore[arg-type]
            market_efficiency={
                "symbol": "XAUUSD",
                "timeframe": "M15",
                "score": 80,
                "state": "Clean Trend",
            },  # type: ignore[arg-type]
            timestamp=ts,
        )

        items = extractor.extract_evidence(sm)
        assert len(items) >= 2
        assert any(i.category == "SmartMoney" for i in items)

    def test_context_extractor(self):
        extractor = ContextEvidenceExtractor()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        summary = MarketContextSummary(
            regime="Strong Trend",
            confidence=90,
            session="London Session",
            volatility="High",
            trend_quality=85,
            efficiency=80,
            participation=90,
            overall_score=88,
        )
        ctx = MarketContextResponse(
            symbol="XAUUSD",
            timeframe="M15",
            market_context=summary,
            regime_detail=RegimeClassification(
                regime="Strong Trend", confidence=90, evidence=[]
            ),
            session_detail=SessionAnalysis(
                session="London Session",
                utc_time="10:00 UTC",
                expected_liquidity="High",
            ),
            volatility_detail=VolatilityMetrics(
                score=80, regime="High", atr_percentile=80.0, is_expanding=True
            ),
            trend_quality_detail=TrendQuality(
                score=85, cleanliness="Good", momentum_persistence=80.0, explanation=""
            ),
            efficiency_detail=ContextEfficiency(
                state="Efficient",
                wick_body_ratio=1.0,
                gap_frequency=0.0,
                delivery_score=80,
            ),
            participation_detail=ParticipationMetrics(
                score=90, relative_volume=2.0, classification="Institutional Heavy"
            ),
            timestamp=ts,
        )

        items = extractor.extract_evidence(ctx)
        assert len(items) >= 3
        assert any(i.category == "MarketContext" for i in items)
        assert any(i.category == "Participation" for i in items)
