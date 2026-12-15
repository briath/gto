from __future__ import annotations

from typing import Any

from app.core.mock_decision import MockDecisionEngine
from app.models.schemas import DecisionAnalysis, PokerSituation


class MockSolverAdapter:
    name = "mock_solver"

    def __init__(self) -> None:
        self._engine = MockDecisionEngine()

    def can_solve(self, situation: PokerSituation) -> bool:
        active_players = [player for player in situation.players if player.is_active]
        return len(active_players) == 2

    def build_input(self, situation: PokerSituation) -> PokerSituation:
        return situation

    def run(self, solver_input: PokerSituation) -> DecisionAnalysis:
        return self._engine.analyze(solver_input)

    def parse_output(self, raw_output: Any) -> DecisionAnalysis:
        if isinstance(raw_output, DecisionAnalysis):
            return raw_output
        return DecisionAnalysis.model_validate(raw_output)

