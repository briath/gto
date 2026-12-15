from __future__ import annotations

from typing import Optional, Protocol

from sqlalchemy.orm import Session

from app.core.mock_decision import MockDecisionEngine
from app.core.normalization import build_cache_key
from app.core.solver_quality import attach_quality_metadata
from app.db.repositories import read_analysis_from_cache, save_analysis_to_cache
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings


class DecisionEngine(Protocol):
    def analyze(self, situation: PokerSituation) -> DecisionAnalysis:
        ...


class CompositeDecisionEngine:
    def __init__(self, fallback_engine: Optional[DecisionEngine] = None):
        self.fallback_engine = fallback_engine or MockDecisionEngine()

    def analyze(self, situation: PokerSituation, db: Session, settings: SolverSettings = None) -> DecisionAnalysis:
        cache_key = build_cache_key(situation, settings)
        cached = read_analysis_from_cache(db, cache_key)
        if cached is not None:
            return attach_quality_metadata(cached, situation)

        analysis = self.fallback_engine.analyze(situation)
        analysis = attach_quality_metadata(analysis, situation)
        save_analysis_to_cache(db, situation, analysis, settings)
        return analysis
