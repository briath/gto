from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def situation_data(board_cards=None):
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
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def settings_payload():
    return SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json")


def analysis_payload(confidence=0.9):
    best = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label="Bet 4.5",
        ev_bb=2.4,
        profitability_percent=12.0,
        frequency_percent=65.0,
        verdict=Verdict.BEST,
    )
    check = ActionEvaluation(
        action_type=LegalActionType.CHECK,
        amount=0,
        label="Check",
        ev_bb=0.4,
        profitability_percent=2.0,
        frequency_percent=30.0,
        verdict=Verdict.PLUS_EV,
    )
    bad_raise = ActionEvaluation(
        action_type=LegalActionType.RAISE,
        amount=14.0,
        label="Raise 14",
        ev_bb=-0.7,
        profitability_percent=-3.5,
        frequency_percent=5.0,
        verdict=Verdict.MINUS_EV,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=best,
        legal_actions=[],
        action_evaluations=[check, bad_raise, best],
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 6.5,
            "spr": 4.3,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=confidence,
        explanation="phase34",
    ).model_dump(mode="json")


def save_solution(board_cards=None, config_name="phase34"):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(board_cards=board_cards),
            "settings": settings_payload(),
            "analysis": analysis_payload(),
            "solver_kind": "fake_external_solver",
            "config_name": config_name,
        },
    )
    assert response.status_code == 200
    return response.json()


def real_answer_payload(**overrides):
    payload = {
        "situation": situation_data(),
        "settings": settings_payload(),
        "solver_kind": "fake_external_solver",
        "config_name": "phase34",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": True,
    }
    payload.update(overrides)
    return payload


def test_real_answer_includes_exact_recommendation_contract():
    saved = save_solution()

    response = client.post("/real-answer", json=real_answer_payload())

    assert response.status_code == 200
    body = response.json()
    recommendation = body["recommendation"]
    assert body["source"] == "library"
    assert recommendation["source"] == "library"
    assert recommendation["status"] == "ready"
    assert recommendation["is_exact"] is True
    assert recommendation["is_similar"] is False
    assert recommendation["is_fallback"] is False
    assert recommendation["confidence"] == 0.9
    assert recommendation["recommended_action"]["label"] == "Bet 4.5"
    assert recommendation["recommended_action"]["ev_delta_from_best"] == 0
    assert recommendation["best_ev_bb"] == 2.4
    assert [action["label"] for action in recommendation["actions"]] == ["Bet 4.5", "Check", "Raise 14"]
    assert recommendation["actions"][1]["ev_delta_from_best"] == -2.0
    assert recommendation["actions"][2]["is_minus_ev"] is True
    assert body["solution_id"] == saved["solution"]["solution_id"]


def test_real_answer_includes_similar_recommendation_with_warning():
    saved = save_solution(board_cards=["Qh", "7s", "2d"], config_name="phase34 similar")

    response = client.post(
        "/real-answer",
        json=real_answer_payload(
            situation=situation_data(board_cards=["Qh", "7s", "3d"]),
            min_similarity=0.5,
            allow_mock_fallback=False,
        ),
    )

    assert response.status_code == 200
    body = response.json()
    recommendation = body["recommendation"]
    assert body["status"] == "similar"
    assert body["source"] == "similar_library"
    assert body["matched_solution_id"] == saved["solution"]["solution_id"]
    assert recommendation["is_similar"] is True
    assert recommendation["similarity_score"] == body["similarity_score"]
    assert recommendation["confidence"] < 0.9
    assert "exact GTO" in recommendation["warning"]


def test_real_answer_includes_fallback_recommendation_with_low_confidence():
    response = client.post(
        "/real-answer",
        json=real_answer_payload(allow_similar=False, allow_mock_fallback=True),
    )

    assert response.status_code == 200
    body = response.json()
    recommendation = body["recommendation"]
    assert body["status"] == "fallback"
    assert body["source"] == "mock_fallback"
    assert recommendation["source"] == "mock_fallback"
    assert recommendation["is_fallback"] is True
    assert recommendation["confidence"] <= 0.45
    assert recommendation["recommended_action"]
    assert "не GTO" in recommendation["warning"]


def test_queued_answer_has_no_recommendation_until_solver_finishes():
    response = client.post(
        "/real-answer",
        json=real_answer_payload(auto_queue=True, allow_mock_fallback=False, allow_similar=False),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "queued"
    assert body["recommendation"] is None
