from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, DerivedMetrics, LegalAction, LegalActionType, PokerSituation, SolverSettings, Street, Verdict


client = TestClient(app)


def _situation(hero_cards=None, board_cards=None):
    return {
        "hero_cards": hero_cards or ["Ah", "Kh"],
        "board_cards": board_cards or ["As", "7d", "2c"],
        "players": [
            {"seat": 0, "stack": 40, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 36, "is_active": True, "position": "BB"},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1,
        "ante": 0,
        "pot_size": 6.5,
        "current_bet": 0,
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def _settings():
    return SolverSettings()


def _payload(situation=None, **overrides):
    payload = {
        "situation": situation or _situation(),
        "settings": _settings().model_dump(mode="json"),
        "solver_kind": "texas_solver",
        "solver_version": None,
        "config_name": "phase100",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": False,
        "queue_if_similar": False,
        "min_similarity": 0.65,
        "actor": "phase100_actor",
        "request_label": "phase100 advice",
    }
    payload.update(overrides)
    return payload


def _analysis():
    actions = [
        ActionEvaluation(
            action_type=LegalActionType.BET,
            amount=4.0,
            label="Bet 4.0",
            ev_bb=2.8,
            profitability_percent=78,
            frequency_percent=70,
            verdict=Verdict.BEST,
        ),
        ActionEvaluation(
            action_type=LegalActionType.CHECK,
            amount=0,
            label="Check",
            ev_bb=1.3,
            profitability_percent=58,
            frequency_percent=30,
            verdict=Verdict.PLUS_EV,
        ),
    ]
    return DecisionAnalysis(
        source="solver",
        recommended_action=actions[0],
        legal_actions=[
            LegalAction(action_type=LegalActionType.CHECK, amount=0, label="Check"),
            LegalAction(action_type=LegalActionType.BET, amount=4.0, label="Bet 4.0"),
        ],
        action_evaluations=actions,
        metrics=DerivedMetrics(
            effective_stack=36,
            hero_stack_bb=40,
            pot_bb=6.5,
            spr=5.5,
            amount_to_call=0,
            pot_odds=None,
            min_raise=1,
        ),
        confidence=0.93,
        explanation="phase100 exact advice",
        metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
    )


def _save_exact_solution(situation_payload):
    situation = PokerSituation.model_validate(situation_payload)
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(db, _settings(), "phase100", "texas_solver", None)
        solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, _analysis())
        return spot.spot_id, solution.solution_id


def test_decision_advice_returns_exact_contract():
    situation = _situation(hero_cards=["Ah", "Kh"], board_cards=["As", "7d", "2c"])
    spot_id, solution_id = _save_exact_solution(situation)

    response = client.post("/decision/advice", json=_payload(situation))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["source_label_ru"] == "Точное решение из базы"
    assert body["spot_id"] == spot_id
    assert body["solution_id"] == solution_id
    assert body["best_action"]["label"] == "Bet 4.0"
    assert body["best_action"]["category"] == "best"
    assert "Лучшее действие" in body["summary_ru"]
    assert "Check" in body["legal_actions"]
    assert body["advisor_response"]["decision_id"] is not None


def test_decision_advice_reports_missing_solution_without_fallback():
    situation = _situation(hero_cards=["9h", "8h"], board_cards=["Qs", "7c", "2d"])

    response = client.post("/decision/advice", json=_payload(situation))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "no_solution"
    assert body["source"] == "none"
    assert body["best_action"] is None
    assert body["actions"] == []
    assert body["next_steps"]


def test_decision_advice_can_use_mock_fallback_with_low_confidence():
    situation = _situation(hero_cards=["6h", "5h"], board_cards=["Ts", "7d", "2c"])

    response = client.post("/decision/advice", json=_payload(situation, allow_mock_fallback=True))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "fallback"
    assert body["source"] == "mock_fallback"
    assert body["confidence_level"] == "low"
    assert body["best_action"] is not None
    assert any("fallback" in warning.lower() or "demo" in warning.lower() for warning in body["warnings"])
