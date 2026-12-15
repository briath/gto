from __future__ import annotations

import math
from typing import Any, Dict, List, Literal

from pydantic import BaseModel, ConfigDict

from app.models.schemas import ActionEvaluation, DecisionAnalysis, PokerSituation


QualityStatus = Literal["validated", "warning", "failed", "unsupported"]


class QualityCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    status: Literal["ok", "warning", "failed", "unsupported"]
    message: str


class SolverQualityResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: QualityStatus
    checks: List[QualityCheck]
    warnings: List[str]


class SolverQualityResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis: DecisionAnalysis
    quality: SolverQualityResult


def attach_quality_metadata(analysis: DecisionAnalysis, situation: PokerSituation) -> DecisionAnalysis:
    quality = evaluate_solver_quality(analysis, situation)
    metadata = dict(analysis.metadata or {})
    metadata.update(
        {
            "quality_status": quality.status,
            "quality_checks": [check.model_dump() for check in quality.checks],
            "quality_warnings": quality.warnings,
        }
    )
    return analysis.model_copy(update={"metadata": metadata})


def evaluate_solver_quality(analysis: DecisionAnalysis, situation: PokerSituation) -> SolverQualityResult:
    checks = [
        _scope_check(analysis, situation),
        _actions_exist_check(analysis.action_evaluations),
        _frequency_sum_check(analysis.action_evaluations),
        _finite_frequency_check(analysis.action_evaluations),
        _ev_presence_check(analysis),
        _finite_ev_check(analysis),
        _recommended_action_check(analysis),
        _ev_sanity_check(analysis),
        _high_frequency_ev_alignment_check(analysis),
        _mixed_action_ev_gap_check(analysis),
    ]
    warnings = [check.message for check in checks if check.status == "warning"]
    if any(check.status == "unsupported" for check in checks):
        status: QualityStatus = "unsupported"
    elif any(check.status == "failed" for check in checks):
        status = "failed"
    elif warnings:
        status = "warning"
    else:
        status = "validated"
    return SolverQualityResult(status=status, checks=checks, warnings=warnings)


def _metadata(analysis: DecisionAnalysis) -> Dict[str, Any]:
    return analysis.metadata or {}


def _has_ev(analysis: DecisionAnalysis) -> bool:
    metadata = _metadata(analysis)
    if "has_real_ev" in metadata or "has_approx_ev" in metadata:
        return metadata.get("has_real_ev") is True or metadata.get("has_approx_ev") is True
    return analysis.source in {"mock", "approx_model"}


def _scope_check(analysis: DecisionAnalysis, situation: PokerSituation) -> QualityCheck:
    metadata = _metadata(analysis)
    if metadata.get("node_resolution") == "chance_node_not_supported":
        return QualityCheck(
            name="scope_supported",
            status="unsupported",
            message="Resolved node is a chance node; future-street traversal is not supported yet.",
        )
    if metadata.get("solver_kind") == "texas_solver":
        if situation.street.value not in {"flop", "turn", "river"} or len(situation.players) != 2:
            return QualityCheck(
                name="scope_supported",
                status="unsupported",
                message="Current TexasSolver integration is validated only for heads-up postflop spots.",
            )
        if str(metadata.get("node_resolution", "resolved")).startswith("chance_card_not"):
            return QualityCheck(
                name="scope_supported",
                status="unsupported",
                message=f"Could not resolve chance card: {metadata.get('node_resolution')}.",
            )
    return QualityCheck(name="scope_supported", status="ok", message="Spot is inside the currently checked scope.")


def _actions_exist_check(evaluations: List[ActionEvaluation]) -> QualityCheck:
    if not evaluations:
        return QualityCheck(name="actions_exist", status="failed", message="No action evaluations were returned.")
    return QualityCheck(name="actions_exist", status="ok", message="Action evaluations are present.")


def _frequency_sum_check(evaluations: List[ActionEvaluation]) -> QualityCheck:
    if not evaluations:
        return QualityCheck(name="frequency_sum", status="failed", message="Cannot check frequencies without actions.")
    total = sum(action.frequency_percent for action in evaluations)
    if abs(total - 100.0) <= 2.0:
        return QualityCheck(name="frequency_sum", status="ok", message=f"Frequencies sum to {total:.2f}%.")
    return QualityCheck(name="frequency_sum", status="warning", message=f"Frequencies sum to {total:.2f}%, expected about 100%.")


def _finite_frequency_check(evaluations: List[ActionEvaluation]) -> QualityCheck:
    invalid = [action.label for action in evaluations if not _finite(action.frequency_percent)]
    if invalid:
        return QualityCheck(name="finite_frequencies", status="failed", message=f"Invalid frequencies for: {', '.join(invalid)}.")
    return QualityCheck(name="finite_frequencies", status="ok", message="All frequencies are finite.")


def _ev_presence_check(analysis: DecisionAnalysis) -> QualityCheck:
    metadata = _metadata(analysis)
    if _has_ev(analysis):
        source = metadata.get("ev_source", "analysis")
        return QualityCheck(name="ev_present", status="ok", message=f"EV is present from {source}.")
    if analysis.source == "solver":
        reason = metadata.get("ev_unavailable_reason")
        suffix = f" Reason: {reason}." if reason else ""
        return QualityCheck(name="ev_present", status="warning", message=f"Solver result has no real EV; actions are ranked by frequency.{suffix}")
    return QualityCheck(name="ev_present", status="ok", message="Non-solver analysis can use heuristic EV.")


def _finite_ev_check(analysis: DecisionAnalysis) -> QualityCheck:
    if not _has_ev(analysis):
        return QualityCheck(name="finite_ev", status="warning", message="EV values are unavailable.")
    invalid = [action.label for action in analysis.action_evaluations if not _finite(action.ev_bb)]
    if invalid:
        return QualityCheck(name="finite_ev", status="failed", message=f"Invalid EV values for: {', '.join(invalid)}.")
    return QualityCheck(name="finite_ev", status="ok", message="All EV values are finite.")


def _recommended_action_check(analysis: DecisionAnalysis) -> QualityCheck:
    if not analysis.action_evaluations:
        return QualityCheck(name="recommended_action", status="failed", message="No actions to compare.")
    if _has_ev(analysis):
        best = max(analysis.action_evaluations, key=lambda action: action.ev_bb)
        metric = "EV"
    else:
        best = max(analysis.action_evaluations, key=lambda action: action.frequency_percent)
        metric = "frequency"
    if _same_action(best, analysis.recommended_action):
        return QualityCheck(name="recommended_action", status="ok", message=f"Recommended action has the best {metric}.")
    return QualityCheck(
        name="recommended_action",
        status="failed",
        message=f"Recommended action does not match the best {metric} action.",
    )


def _ev_sanity_check(analysis: DecisionAnalysis) -> QualityCheck:
    if not _has_ev(analysis):
        return QualityCheck(name="ev_sanity", status="warning", message="Cannot run EV sanity check without EV.")
    metrics = analysis.metrics
    bound = max((metrics.effective_stack + metrics.pot_bb) * 1.25, 10.0)
    absurd = [action.label for action in analysis.action_evaluations if abs(action.ev_bb) > bound]
    if absurd:
        return QualityCheck(name="ev_sanity", status="warning", message=f"EV magnitude looks unusual for: {', '.join(absurd)}.")
    return QualityCheck(name="ev_sanity", status="ok", message="EV magnitudes are within a broad sanity bound.")


def _mixed_action_ev_gap_check(analysis: DecisionAnalysis) -> QualityCheck:
    if not _has_ev(analysis):
        return QualityCheck(name="mixed_action_ev_gap", status="warning", message="Cannot compare mixed-action EV without EV.")
    active = [action for action in analysis.action_evaluations if action.frequency_percent >= 10.0]
    if len(active) < 2:
        return QualityCheck(name="mixed_action_ev_gap", status="ok", message="No multi-action mix above the diagnostic threshold.")
    best_ev = max(action.ev_bb for action in active)
    worst_ev = min(action.ev_bb for action in active)
    gap = best_ev - worst_ev
    if gap > 1.0:
        return QualityCheck(name="mixed_action_ev_gap", status="warning", message=f"Mixed actions differ by {gap:.2f}bb EV.")
    return QualityCheck(name="mixed_action_ev_gap", status="ok", message=f"Mixed actions are within {gap:.2f}bb EV.")


def _high_frequency_ev_alignment_check(analysis: DecisionAnalysis) -> QualityCheck:
    if not _has_ev(analysis):
        return QualityCheck(name="high_frequency_ev_alignment", status="warning", message="Cannot compare high-frequency actions without EV.")
    if not analysis.action_evaluations:
        return QualityCheck(name="high_frequency_ev_alignment", status="failed", message="No actions to compare.")
    best_ev = max(action.ev_bb for action in analysis.action_evaluations)
    suspicious = [
        f"{action.label} ({best_ev - action.ev_bb:.2f}bb below best)"
        for action in analysis.action_evaluations
        if action.frequency_percent >= 70.0 and best_ev - action.ev_bb > 0.25
    ]
    if suspicious:
        return QualityCheck(
            name="high_frequency_ev_alignment",
            status="warning",
            message=f"High-frequency action is not close to best EV: {', '.join(suspicious)}.",
        )
    return QualityCheck(name="high_frequency_ev_alignment", status="ok", message="High-frequency actions are close to best EV.")


def _finite(value: float) -> bool:
    return math.isfinite(float(value))


def _same_action(left: ActionEvaluation, right: ActionEvaluation) -> bool:
    return left.action_type == right.action_type and abs(left.amount - right.amount) <= 1e-6
