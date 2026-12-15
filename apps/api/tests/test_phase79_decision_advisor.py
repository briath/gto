from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, DerivedMetrics, LegalAction, LegalActionType, PokerSituation, SolverSettings, Street, Verdict


client = TestClient(app)


def _situation(hero_cards=None, board_cards=None, stack=30):
    return {
        "hero_cards": hero_cards or ["Ah", "Kh"],
        "board_cards": board_cards or ["As", "7d", "2c"],
        "players": [
            {"seat": 0, "stack": stack, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": stack, "is_active": True, "position": "BB"},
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
        "config_name": "phase79",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": False,
        "queue_if_similar": False,
        "min_similarity": 0.65,
        "actor": "phase79_actor",
    }
    payload.update(overrides)
    return payload


def _analysis(best_label="Bet 3.0"):
    actions = [
        ActionEvaluation(
            action_type=LegalActionType.BET,
            amount=3.0,
            label=best_label,
            ev_bb=2.4,
            profitability_percent=74,
            frequency_percent=68,
            verdict=Verdict.BEST,
        ),
        ActionEvaluation(
            action_type=LegalActionType.CHECK,
            amount=0,
            label="Check",
            ev_bb=1.1,
            profitability_percent=55,
            frequency_percent=32,
            verdict=Verdict.PLUS_EV,
        ),
    ]
    return DecisionAnalysis(
        source="solver",
        recommended_action=actions[0],
        legal_actions=[
            LegalAction(action_type=LegalActionType.CHECK, amount=0, label="Check"),
            LegalAction(action_type=LegalActionType.BET, amount=3.0, label=best_label),
        ],
        action_evaluations=actions,
        metrics=DerivedMetrics(
            effective_stack=30,
            hero_stack_bb=30,
            pot_bb=6.5,
            spr=4.6,
            amount_to_call=0,
            pot_odds=None,
            min_raise=1,
        ),
        confidence=0.92,
        explanation="phase79 exact test",
        metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
    )


def _save_exact_solution(situation_payload):
    situation = PokerSituation.model_validate(situation_payload)
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(db, _settings(), "phase79", "texas_solver", None)
        solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, _analysis())
        return spot.spot_id, solution.solution_id


def test_decision_advisor_returns_exact_library_recommendation():
    situation = _situation(hero_cards=["Ah", "Kh"])
    spot_id, solution_id = _save_exact_solution(situation)

    response = client.post("/decision/recommend", json=_payload(situation, actor="phase79_exact"))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["spot_id"] == spot_id
    assert body["solution_id"] == solution_id
    assert body["best_action"]["label"] == "Bet 3.0"
    assert body["confidence_level"] == "high"
    assert body["decision_id"] is not None


def test_decision_advisor_queues_missing_exact_spot():
    response = client.post(
        "/decision/recommend",
        json=_payload(
            _situation(hero_cards=["Qh", "Jh"], board_cards=["Qs", "8d", "3c"]),
            actor="phase79_queue",
            auto_queue=True,
        ),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "queued"
    assert body["source"] == "queued"
    assert body["job_id"] is not None
    assert body["best_action"] is None
    assert body["confidence_level"] == "unavailable"


def test_decision_advisor_can_return_mock_fallback_when_explicitly_enabled():
    response = client.post(
        "/decision/recommend",
        json=_payload(
            _situation(hero_cards=["9h", "8h"], board_cards=["Ts", "7d", "2c"]),
            actor="phase79_fallback",
            allow_mock_fallback=True,
        ),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "fallback"
    assert body["source"] == "mock_fallback"
    assert body["best_action"] is not None
    assert body["confidence_level"] == "low"


def test_decision_advisor_rejects_duplicate_cards():
    bad = _situation(hero_cards=["Ah", "Kh"], board_cards=["Ah", "7d", "2c"])

    response = client.post("/decision/recommend", json=_payload(bad))

    assert response.status_code == 422


def test_decision_advisor_recent_history_filters_by_actor():
    response = client.post(
        "/decision/recommend",
        json=_payload(
            _situation(hero_cards=["6h", "6d"], board_cards=["6s", "4d", "2c"]),
            actor="phase79_history",
            auto_queue=True,
        ),
    )
    assert response.status_code == 200

    history = client.get("/decision/recent", params={"actor": "phase79_history"})

    assert history.status_code == 200
    body = history.json()
    assert body["total_count"] >= 1
    assert "phase79_history" in body["actor_counts"]
    assert all('"actor":"phase79_history"' in event["metadata_json"] for event in body["events"])
