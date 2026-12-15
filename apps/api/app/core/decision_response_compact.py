from __future__ import annotations

from typing import Any, Dict

from app.models.schemas import DecisionJsonResponse


def compact_decision_json_response(response: DecisionJsonResponse) -> Dict[str, Any]:
    return {
        "status": response.status,
        "source": response.source,
        "confidence": response.confidence,
        "confidence_level": response.confidence_level,
        "summary_ru": response.summary_ru,
        "explanation_ru": response.explanation_ru,
        "best_action": _action(response.best_action),
        "plus_ev_actions": [_action(action) for action in response.plus_ev_actions],
        "mixed_actions": [_action(action) for action in response.mixed_actions],
        "minus_ev_actions": [_action(action) for action in response.minus_ev_actions],
        "bad_actions": [_action(action) for action in response.bad_actions],
        "legal_actions": response.legal_actions,
        "warnings": response.warnings,
        "missing_fields": response.missing_fields,
        "errors": response.errors,
        "spot_id": response.spot_id,
        "solution_id": response.solution_id,
        "job_id": response.job_id,
        "similarity_score": response.similarity_score,
        "stack_pressure": response.derived_input.get("stack_pressure") if response.derived_input else None,
    }


def _action(action) -> Dict[str, Any] | None:
    if action is None:
        return None
    return {
        "action_type": action.action_type,
        "label": action.label,
        "amount": action.amount,
        "ev_bb": action.ev_bb,
        "ev_delta_from_best": action.ev_delta_from_best,
        "frequency_percent": action.frequency_percent,
        "profitability_percent": action.profitability_percent,
        "category": action.category,
        "summary_ru": action.summary_ru,
    }
