from app.core.solver_quality import attach_quality_metadata, evaluate_solver_quality
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, PokerSituation, Verdict


def situation_data():
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": ["Qh", "7s", "3d"],
        "players": [
            {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1.0,
        "ante": 0.0,
        "pot_size": 6.5,
        "current_bet": 0.0,
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def analysis_with_actions(actions):
    return DecisionAnalysis(
        source="solver",
        recommended_action=actions[0],
        legal_actions=[],
        action_evaluations=actions,
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 6.5,
            "spr": 4.3,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.8,
        explanation="test",
        metadata={"solver_kind": "texas_solver", "has_real_ev": True, "ev_source": "texas_solver_action_evs"},
    )


def action(action_type, amount, ev, frequency, verdict=Verdict.MIXED):
    return ActionEvaluation(
        action_type=LegalActionType(action_type),
        amount=amount,
        label=f"{action_type} {amount}",
        ev_bb=ev,
        profitability_percent=ev * 10,
        frequency_percent=frequency,
        verdict=verdict,
    )


def test_quality_validates_clean_solver_ev():
    situation = PokerSituation.model_validate(situation_data())
    actions = [
        action("bet", 2.0, 0.4, 60.0, Verdict.BEST),
        action("check", 0.0, 0.2, 40.0),
    ]
    analysis = analysis_with_actions(actions)

    quality = evaluate_solver_quality(analysis, situation)

    assert quality.status == "validated"
    assert not quality.warnings


def test_quality_fails_when_recommendation_is_not_best_ev():
    situation = PokerSituation.model_validate(situation_data())
    actions = [
        action("check", 0.0, 0.1, 90.0),
        action("bet", 2.0, 0.5, 10.0, Verdict.BEST),
    ]
    analysis = analysis_with_actions(actions)

    quality = evaluate_solver_quality(analysis, situation)

    assert quality.status == "failed"
    assert any(check.name == "recommended_action" and check.status == "failed" for check in quality.checks)


def test_quality_warns_when_solver_ev_is_missing():
    situation = PokerSituation.model_validate(situation_data())
    actions = [
        action("check", 0.0, 0.0, 75.0, Verdict.BEST),
        action("bet", 2.0, 0.0, 25.0),
    ]
    analysis = analysis_with_actions(actions).model_copy(
        update={"metadata": {"solver_kind": "texas_solver", "has_real_ev": False, "ev_source": "not_available"}}
    )

    quality = evaluate_solver_quality(analysis, situation)

    assert quality.status == "warning"
    assert any(check.name == "ev_present" and check.status == "warning" for check in quality.checks)


def test_attach_quality_metadata_adds_status_and_checks():
    situation = PokerSituation.model_validate(situation_data())
    actions = [
        action("bet", 2.0, 0.4, 60.0, Verdict.BEST),
        action("check", 0.0, 0.2, 40.0),
    ]
    analysis = attach_quality_metadata(analysis_with_actions(actions), situation)

    assert analysis.metadata is not None
    assert analysis.metadata["quality_status"] == "validated"
    assert len(analysis.metadata["quality_checks"]) > 0
