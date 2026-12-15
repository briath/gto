from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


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


def settings_payload():
    return SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s").model_dump(mode="json")


def analysis_payload(label: str, ev: float, solver_kind: str):
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label=label,
        ev_bb=ev,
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
        explanation=label,
        metadata={"quality_status": "ok", "ev_source": "test", "solver_kind": solver_kind},
    ).model_dump(mode="json")


def save_solution(solver_kind: str, label: str, ev: float):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(),
            "settings": settings_payload(),
            "analysis": analysis_payload(label, ev, solver_kind),
            "solver_kind": solver_kind,
            "config_name": f"phase35 {solver_kind}",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_real_answer_prefers_real_solver_solution_over_demo_solution():
    save_solution("fake_external_solver", "Demo Bet", 1.0)
    saved_real = save_solution("texas_solver", "Real Bet", 2.0)

    response = client.post(
        "/real-answer",
        json={
            "situation": situation_data(),
            "settings": settings_payload(),
            "solver_kind": "fake_external_solver",
            "config_name": "phase35 request fake",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["solver_kind"] == "texas_solver"
    assert body["is_real_solver"] is True
    assert body["is_demo_solver"] is False
    assert body["quality_status"] == "ok"
    assert body["ev_source"] == "test"
    assert body["solution_id"] == saved_real["solution"]["solution_id"]
    assert body["recommendation"]["recommended_action"]["label"] == "Real Bet"


def test_solution_detail_marks_demo_solver_source():
    saved_demo = save_solution("fake_external_solver", "Demo Bet", 1.0)

    detail = client.get(f"/spot-library/solutions/{saved_demo['solution']['solution_id']}/detail")

    assert detail.status_code == 200
    body = detail.json()
    assert body["solver_kind"] == "fake_external_solver"
    assert body["is_demo_solver"] is True
    assert body["is_real_solver"] is False
