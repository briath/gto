from app.core.recommendation_builder import build_real_recommendation
from app.main import _decision_action_option, _decision_explanation_ru, _decision_summary_ru
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, Verdict


def _action(label: str, ev_bb: float, frequency_percent: float, verdict: Verdict) -> ActionEvaluation:
    action_type = LegalActionType.CHECK if label == "Check" else LegalActionType.BET
    amount = 0 if action_type == LegalActionType.CHECK else 3.0
    return ActionEvaluation(
        action_type=action_type,
        amount=amount,
        label=label,
        ev_bb=ev_bb,
        profitability_percent=ev_bb * 5,
        frequency_percent=frequency_percent,
        verdict=verdict,
    )


def _analysis() -> DecisionAnalysis:
    best = _action("Bet 75%", 3.0, 70.0, Verdict.BEST)
    close = _action("Bet 33%", 2.9, 25.0, Verdict.BEST)
    far_positive = _action("Check", 1.0, 5.0, Verdict.BEST)
    negative = _action("Bet 150%", -0.4, 0.0, Verdict.PLUS_EV)
    return DecisionAnalysis(
        source="solver",
        recommended_action=best,
        legal_actions=[],
        action_evaluations=[far_positive, negative, close, best],
        metrics={
            "effective_stack": 38.0,
            "hero_stack_bb": 40.0,
            "pot_bb": 6.5,
            "spr": 5.8,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.93,
        explanation="phase154",
    )


def test_recommendation_categories_are_derived_from_ev_not_raw_verdict():
    recommendation = build_real_recommendation(_analysis(), status="ready", source="library")

    assert recommendation is not None
    assert [action.label for action in recommendation.actions] == ["Bet 75%", "Bet 33%", "Check", "Bet 150%"]
    assert [action.is_best for action in recommendation.actions] == [True, False, False, False]
    assert recommendation.actions[0].verdict == "best"
    assert recommendation.actions[1].verdict == "plus_ev"
    assert recommendation.actions[2].verdict == "mixed"
    assert recommendation.actions[3].verdict == "minus_ev"


def test_decision_action_option_uses_mixed_and_minus_groups():
    recommendation = build_real_recommendation(_analysis(), status="ready", source="library")
    options = [_decision_action_option(action) for action in recommendation.actions]

    assert [option.category for option in options] == ["best", "plus_ev", "mixed", "minus_ev"]
    assert "Лучшее действие" in options[0].summary_ru
    assert "Смешанное действие" in options[2].summary_ru
    assert "Минусовое действие" in options[3].summary_ru


def test_best_action_summary_is_honest_when_best_ev_is_negative():
    action = _action("Check", -0.1, 100.0, Verdict.BEST)
    analysis = DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[],
        action_evaluations=[action],
        metrics={
            "effective_stack": 38.0,
            "hero_stack_bb": 40.0,
            "pot_bb": 6.5,
            "spr": 5.8,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.8,
        explanation="phase161",
    )

    recommendation = build_real_recommendation(analysis, status="ready", source="library")
    option = _decision_action_option(recommendation.actions[0])

    assert option.category == "best"
    assert "EV отрицательный" in option.summary_ru
    assert "наименее минусовый" in option.summary_ru


def test_decision_summary_is_honest_when_best_ev_is_negative():
    class Advisor:
        source = "library"
        confidence_level = "high"
        status = "ready"

    action = _action("Check", -0.1, 100.0, Verdict.BEST)
    analysis = DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[],
        action_evaluations=[action],
        metrics={
            "effective_stack": 38.0,
            "hero_stack_bb": 40.0,
            "pot_bb": 6.5,
            "spr": 5.8,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.8,
        explanation="phase163",
    )
    recommendation = build_real_recommendation(analysis, status="ready", source="library")
    option = _decision_action_option(recommendation.actions[0])

    summary = _decision_summary_ru(Advisor(), option)

    assert "Лучший доступный вариант" in summary
    assert "EV отрицательный" in summary


def test_decision_explanation_lists_action_groups_in_russian():
    class Advisor:
        source = "library"
        explanation = "Solver answer."

    recommendation = build_real_recommendation(_analysis(), status="ready", source="library")
    options = [_decision_action_option(action) for action in recommendation.actions]

    explanation = _decision_explanation_ru(Advisor(), options[0], options)

    assert "Плюсовые альтернативы" in explanation
    assert "Смешанные варианты" in explanation
    assert "Минусовые действия" in explanation
    assert "Лучше избегать" in explanation
