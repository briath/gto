from __future__ import annotations

from typing import Any, Protocol

from app.models.schemas import DecisionAnalysis, PokerSituation


class SolverAdapter(Protocol):
    name: str

    def can_solve(self, situation: PokerSituation) -> bool:
        ...

    def build_input(self, situation: PokerSituation) -> Any:
        ...

    def run(self, solver_input: Any) -> Any:
        ...

    def parse_output(self, raw_output: Any) -> DecisionAnalysis:
        ...

