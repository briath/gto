from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def situation_data(street="flop", board_cards=None):
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": board_cards if board_cards is not None else ["Qh", "7s", "3d"],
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
        "street": street,
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}] if street != "preflop" else [],
    }


def settings_payload():
    return SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json")


def analysis_payload():
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label="Bet 4.5",
        ev_bb=2.4,
        profitability_percent=12.0,
        frequency_percent=65.0,
        verdict=Verdict.BEST,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[],
        action_evaluations=[action],
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 6.5,
            "spr": 4.3,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.9,
        explanation="phase31",
    ).model_dump(mode="json")


def real_answer_payload(**overrides):
    payload = {
        "situation": situation_data(),
        "settings": settings_payload(),
        "solver_kind": "fake_external_solver",
        "config_name": "phase31",
        "auto_queue": True,
        "allow_mock_fallback": True,
    }
    payload.update(overrides)
    return payload


def test_real_answer_ready_from_library():
    saved = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(),
            "settings": settings_payload(),
            "analysis": analysis_payload(),
            "solver_kind": "fake_external_solver",
            "config_name": "phase31 saved",
        },
    )
    assert saved.status_code == 200

    response = client.post("/real-answer", json=real_answer_payload(auto_queue=False, allow_mock_fallback=False))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["detail"]["recommended_action"]["action_type"] == "bet"
    assert body["solution_id"] == saved.json()["solution"]["solution_id"]


def test_real_answer_queues_job_when_solution_missing():
    response = client.post("/real-answer", json=real_answer_payload(auto_queue=True, allow_mock_fallback=False))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "queued"
    assert body["source"] == "queued"
    assert body["job_id"]
    assert body["job"]["status"] == "queued"


def test_real_answer_mock_fallback_when_allowed():
    response = client.post("/real-answer", json=real_answer_payload(auto_queue=False, allow_mock_fallback=True))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "fallback"
    assert body["source"] == "mock_fallback"
    assert body["analysis"]["recommended_action"]
    assert "не настоящее" in body["message"]


def test_real_answer_rejects_unsupported_spot():
    response = client.post(
        "/real-answer",
        json=real_answer_payload(situation=situation_data(street="preflop", board_cards=[])),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "unsupported"
    assert body["source"] == "unsupported"


def test_real_answer_no_solution_without_queue_or_fallback():
    response = client.post("/real-answer", json=real_answer_payload(auto_queue=False, allow_mock_fallback=False))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "no_solution"
    assert body["source"] == "none"
    assert body["analysis"] is None
