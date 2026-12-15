from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def situation_data(board_cards=None, hero_cards=None, street="flop"):
    return {
        "hero_cards": hero_cards or ["As", "Qs"],
        "board_cards": board_cards or ["Qh", "7s", "3d"],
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
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def settings_payload():
    return SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json")


def analysis_payload(label="Bet 4.5"):
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label=label,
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
        explanation="phase32",
    ).model_dump(mode="json")


def save_solution(situation, label="Bet 4.5"):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation,
            "settings": settings_payload(),
            "analysis": analysis_payload(label),
            "solver_kind": "fake_external_solver",
            "config_name": "phase32 saved",
        },
    )
    assert response.status_code == 200
    return response.json()


def real_answer(situation, **overrides):
    payload = {
        "situation": situation,
        "settings": settings_payload(),
        "solver_kind": "fake_external_solver",
        "config_name": "phase32 real answer",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": True,
        "queue_if_similar": False,
        "min_similarity": 0.65,
    }
    payload.update(overrides)
    response = client.post("/real-answer", json=payload)
    assert response.status_code == 200
    return response.json()


def test_exact_library_wins_over_similar_match():
    target = situation_data(board_cards=["Kc", "8s", "2d"], hero_cards=["Ah", "Kh"])
    similar = situation_data()
    saved_target = save_solution(target, "Exact bet")
    save_solution(similar, "Similar bet")

    body = real_answer(target)

    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["solution_id"] == saved_target["solution"]["solution_id"]
    assert body["matched_solution_id"] is None


def test_real_answer_returns_similar_library_when_exact_missing():
    similar = situation_data()
    saved = save_solution(similar, "Similar bet")
    target = situation_data(board_cards=["Kc", "8s", "2d"], hero_cards=["Ah", "Kh"])

    body = real_answer(target)

    assert body["status"] == "similar"
    assert body["source"] == "similar_library"
    assert body["matched_solution_id"] == saved["solution"]["solution_id"]
    assert body["similarity_score"] >= 0.65
    assert body["match_reasons"]
    assert body["match_warnings"]
    assert "similar answer is not exact GTO" in body["match_warnings"]


def test_real_answer_respects_similarity_threshold_and_allow_flag():
    save_solution(situation_data(), "Similar bet")
    target = situation_data(board_cards=["Kc", "8s", "2d"], hero_cards=["Ah", "Kh"])

    too_strict = real_answer(target, min_similarity=1.0)
    disabled = real_answer(target, allow_similar=False)

    assert too_strict["status"] == "no_solution"
    assert disabled["status"] == "no_solution"


def test_different_street_does_not_match():
    save_solution(situation_data(), "Flop bet")
    target = situation_data(board_cards=["Kc", "8s", "2d", "4h"], hero_cards=["Ah", "Kh"], street="turn")

    body = real_answer(target)

    assert body["status"] == "no_solution"
    assert body["source"] == "none"


def test_queue_if_similar_returns_similar_and_creates_job():
    save_solution(situation_data(), "Similar bet")
    target = situation_data(board_cards=["Kc", "8s", "2d"], hero_cards=["Ah", "Kh"])

    body = real_answer(target, queue_if_similar=True)

    assert body["status"] == "similar"
    assert body["source"] == "similar_library"
    assert body["job_id"]
    assert body["job"]["status"] == "queued"
