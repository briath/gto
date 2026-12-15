from __future__ import annotations

import hashlib
import json
import math
from typing import List

from app.core.state import get_derived_metrics, get_legal_actions
from app.models.schemas import (
    ActionEvaluation,
    DecisionAnalysis,
    LegalAction,
    LegalActionType,
    PokerSituation,
    Verdict,
)


def _stable_unit_interval(seed: str) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    value = int(digest[:12], 16)
    return value / float(0xFFFFFFFFFFFF)


def _situation_seed(situation: PokerSituation) -> str:
    return json.dumps(situation.model_dump(mode="json"), sort_keys=True)


def _base_score(action: LegalAction) -> float:
    return {
        LegalActionType.FOLD: -0.65,
        LegalActionType.CHECK: 0.06,
        LegalActionType.CALL: 0.08,
        LegalActionType.BET: 0.18,
        LegalActionType.RAISE: 0.16,
        LegalActionType.ALL_IN: -0.35,
    }[action.action_type]


def _verdict(ev_bb: float, is_best: bool) -> Verdict:
    if is_best:
        return Verdict.BEST
    if ev_bb >= 0.20:
        return Verdict.PLUS_EV
    if ev_bb >= -0.05:
        return Verdict.MIXED
    if ev_bb >= -0.50:
        return Verdict.MINUS_EV
    return Verdict.BAD


class MockDecisionEngine:
    """Deterministic placeholder until a real solver/cache is integrated."""

    def analyze(self, situation: PokerSituation) -> DecisionAnalysis:
        legal_actions = get_legal_actions(situation)
        metrics = get_derived_metrics(situation)
        seed = _situation_seed(situation)

        raw_evs: List[float] = []
        for index, action in enumerate(legal_actions):
            noise = (_stable_unit_interval(f"{seed}:{index}:{action.label}") - 0.5) * 0.28
            pot_pressure = min(metrics.pot_bb, 20) * 0.006
            spr_penalty = 0.0
            if metrics.spr is not None and metrics.spr < 2 and action.action_type == LegalActionType.ALL_IN:
                spr_penalty = 0.28
            ev = _base_score(action) + noise + pot_pressure + spr_penalty
            raw_evs.append(round(ev, 4))

        best_ev = max(raw_evs) if raw_evs else 0
        exp_values = [math.exp((ev - best_ev) * 3.0) for ev in raw_evs]
        exp_sum = sum(exp_values) or 1.0

        evaluations: List[ActionEvaluation] = []
        pot_bb = metrics.pot_bb if metrics.pot_bb > 0 else 1.0
        for action, ev, exp_value in zip(legal_actions, raw_evs, exp_values):
            is_best = ev == best_ev
            evaluations.append(
                ActionEvaluation(
                    action_type=action.action_type,
                    amount=action.amount,
                    label=action.label,
                    ev_bb=ev,
                    profitability_percent=round((ev / pot_bb) * 100.0, 2),
                    frequency_percent=round((exp_value / exp_sum) * 100.0, 2),
                    verdict=_verdict(ev, is_best),
                )
            )

        evaluations.sort(key=lambda item: item.ev_bb, reverse=True)
        recommended = evaluations[0]
        return DecisionAnalysis(
            source="mock",
            recommended_action=recommended,
            legal_actions=legal_actions,
            action_evaluations=evaluations,
            metrics=metrics,
            confidence=0.35,
            explanation=(
                "Mock analysis only: the app validated the poker state and ranked legal "
                "actions with deterministic placeholder EVs. A real solver/cache will "
                "replace this engine in a later phase."
            ),
            metadata={
                "solver_name": "mock_decision_engine",
                "solver_kind": "mock",
                "real_solver": False,
            },
        )
