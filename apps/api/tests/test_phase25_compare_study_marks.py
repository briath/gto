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


def analysis(bet_ev=2.4, bet_freq=65.0, bet_size=4.5):
    bet = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=bet_size,
        label=f"Bet {bet_size}",
        ev_bb=bet_ev,
        profitability_percent=12.0,
        frequency_percent=bet_freq,
        verdict=Verdict.BEST,
    )
    check = ActionEvaluation(
        action_type=LegalActionType.CHECK,
        amount=0,
        label="Check",
        ev_bb=0.4,
        profitability_percent=2.0,
        frequency_percent=100 - bet_freq,
        verdict=Verdict.PLUS_EV,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=bet,
        legal_actions=[],
        action_evaluations=[bet, check],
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
        explanation="phase25",
        metadata={"quality_status": "validated", "ev_source": "test"},
    )


def save_solution(settings, analysis_payload, name):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(),
            "settings": settings.model_dump(mode="json"),
            "analysis": analysis_payload.model_dump(mode="json"),
            "solver_kind": "fake_external_solver",
            "config_name": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_compare_two_solved_configs_returns_action_deltas():
    base = save_solution(SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs"), analysis(), "phase25 base")
    compare = save_solution(SolverSettings(ip_range="AA,AQs", oop_range="QQ,JTs"), analysis(bet_ev=1.7, bet_freq=48.0), "phase25 compare")

    response = client.post(
        "/spot-library/compare",
        json={
            "spot_id": base["spot"]["spot_id"],
            "base_config_id": base["config"]["config_id"],
            "compare_config_id": compare["config"]["config_id"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    bet_delta = next(delta for delta in body["deltas"] if delta["action_key"] == "bet:4.5")
    assert body["base"]["status"] == "done"
    assert body["compare"]["status"] == "done"
    assert bet_delta["delta_ev_bb"] == -0.7
    assert bet_delta["delta_frequency_percent"] == -17.0


def test_compare_solved_vs_unsolved_and_different_sizes():
    base = save_solution(SolverSettings(ip_range="KK,AKs", oop_range="QQ,JTs"), analysis(bet_size=4.5), "phase25 base unsolved")
    unsolved_config = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="QQ,AQs", oop_range="JJ,JTs").model_dump(mode="json"),
            "name": "phase25 unsolved",
            "solver_kind": "fake_external_solver",
        },
    ).json()

    response = client.post(
        "/spot-library/compare",
        json={
            "spot_id": base["spot"]["spot_id"],
            "base_config_id": base["config"]["config_id"],
            "compare_config_id": unsolved_config["config_id"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["compare"]["status"] == "unsolved"
    assert body["deltas"]
    assert all(delta["compare_ev_bb"] is None for delta in body["deltas"])


def test_compare_returns_404_for_unknown_spot_or_config():
    saved = save_solution(SolverSettings(ip_range="AA,KK", oop_range="QQ,JTs"), analysis(), "phase25 404")
    missing_spot = client.post(
        "/spot-library/compare",
        json={"spot_id": "nope", "base_config_id": saved["config"]["config_id"], "compare_config_id": saved["config"]["config_id"]},
    )
    missing_config = client.post(
        "/spot-library/compare",
        json={"spot_id": saved["spot"]["spot_id"], "base_config_id": saved["config"]["config_id"], "compare_config_id": "nope"},
    )

    assert missing_spot.status_code == 404
    assert missing_config.status_code == 404


def test_study_marks_create_list_and_delete():
    saved = save_solution(SolverSettings(ip_range="AA,AKs", oop_range="TT,JTs"), analysis(), "phase25 marks")
    created = client.post(
        "/study-marks",
        json={
            "spot_id": saved["spot"]["spot_id"],
            "config_id": saved["config"]["config_id"],
            "mark_type": "review",
            "note": "repeat turn barrel family",
        },
    )

    assert created.status_code == 200
    mark = created.json()
    by_type = client.get("/study-marks", params={"mark_type": "review"}).json()
    by_spot = client.get("/study-marks", params={"spot_id": saved["spot"]["spot_id"]}).json()
    deleted = client.delete(f"/study-marks/{mark['id']}")
    missing = client.delete(f"/study-marks/{mark['id']}")

    assert any(item["id"] == mark["id"] for item in by_type)
    assert any(item["id"] == mark["id"] for item in by_spot)
    assert deleted.status_code == 200
    assert missing.status_code == 404
