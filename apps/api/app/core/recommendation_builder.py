from __future__ import annotations

from typing import List, Optional

from app.models.schemas import DecisionAnalysis, RecommendationAction, RealRecommendation


def build_real_recommendation(
    analysis: Optional[DecisionAnalysis],
    status: str,
    source: str,
    similarity_score: Optional[float] = None,
) -> Optional[RealRecommendation]:
    if analysis is None:
        return None

    sorted_actions = _rank_actions(analysis.action_evaluations or [analysis.recommended_action])
    best_ev = max((action.ev_bb for action in sorted_actions), default=analysis.recommended_action.ev_bb)
    actions = [_build_action(action, best_ev, is_best=index == 0) for index, action in enumerate(sorted_actions)]
    recommended = _find_recommended_action(actions, analysis.recommended_action.label)
    if recommended is None:
        recommended = _build_action(
            analysis.recommended_action,
            best_ev,
            is_best=analysis.recommended_action.ev_bb >= best_ev,
        )
    if not _find_recommended_action(actions, recommended.label):
        actions.insert(0, recommended)
    confidence = _confidence_for_source(analysis.confidence, source, similarity_score)
    return RealRecommendation(
        recommended_action=recommended,
        best_ev_bb=best_ev,
        best_frequency_percent=recommended.frequency_percent,
        profitability_percent=recommended.profitability_percent,
        confidence=confidence,
        source=source,
        status=status,
        is_exact=source == "library",
        is_similar=source == "similar_library",
        is_fallback=source == "mock_fallback",
        similarity_score=similarity_score,
        warning=_warning_for_source(source),
        actions=actions,
    )


def _rank_actions(actions) -> List:
    return sorted(
        actions,
        key=lambda action: (
            -action.ev_bb,
            -action.frequency_percent,
            action.label,
        ),
    )


def _build_action(action, best_ev: float, is_best: bool = False) -> RecommendationAction:
    verdict = _normalized_verdict(action.ev_bb, action.frequency_percent, best_ev, is_best)
    return RecommendationAction(
        action_type=action.action_type.value,
        label=action.label,
        amount=action.amount,
        ev_bb=action.ev_bb,
        ev_delta_from_best=round(action.ev_bb - best_ev, 4),
        frequency_percent=action.frequency_percent,
        profitability_percent=action.profitability_percent,
        verdict=verdict,
        is_best=is_best,
        is_plus_ev=action.ev_bb >= 0 and verdict in {"best", "plus_ev", "mixed"},
        is_minus_ev=action.ev_bb < 0 or verdict in {"minus_ev", "bad"},
    )


def _normalized_verdict(ev_bb: float, frequency_percent: float, best_ev: float, is_best: bool) -> str:
    if is_best:
        return "best"
    delta = ev_bb - best_ev
    if ev_bb < -0.05:
        return "minus_ev"
    if delta >= -0.25:
        return "plus_ev"
    if frequency_percent >= 5.0 or ev_bb >= 0:
        return "mixed"
    return "minus_ev"


def _find_recommended_action(actions: List[RecommendationAction], label: str) -> Optional[RecommendationAction]:
    return next((action for action in actions if action.label == label), None)


def _confidence_for_source(base_confidence: float, source: str, similarity_score: Optional[float]) -> float:
    if source == "library":
        value = base_confidence
    elif source == "cache":
        value = base_confidence * 0.95
    elif source == "similar_library":
        value = base_confidence * (similarity_score or 0.0)
    elif source == "mock_fallback":
        value = min(base_confidence, 0.45)
    else:
        value = 0.0
    return round(max(0.0, min(value, 1.0)), 4)


def _warning_for_source(source: str) -> Optional[str]:
    if source == "similar_library":
        return "Похожее решение, не exact GTO."
    if source == "mock_fallback":
        return "Fallback-анализ, не GTO."
    if source == "queued":
        return "Решение еще считается solver job."
    return None
