from fastapi.testclient import TestClient

from app.core.spot_library import build_config_id, build_spot_id
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, PokerSituation, SolverSettings, Verdict


client = TestClient(app)


def situation_data(board=None):
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": board or ["Qh", "7s", "3d"],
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


def analysis():
    action = ActionEvaluation(
        action_type=LegalActionType.CHECK,
        amount=0,
        label="Check",
        ev_bb=0.1,
        profitability_percent=1.5,
        frequency_percent=100,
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
        confidence=0.8,
        explanation="test",
        metadata={
            "quality_status": "validated",
            "node_path": "root",
            "ev_source": "texas_solver_action_evs",
            "run_dir": "solver_runs/test",
        },
    )


def test_spot_id_is_stable_and_board_sensitive():
    first = PokerSituation.model_validate(situation_data())
    second = PokerSituation.model_validate(situation_data())
    different = PokerSituation.model_validate(situation_data(["Ah", "7s", "3d"]))

    assert build_spot_id(first) == build_spot_id(second)
    assert build_spot_id(first) != build_spot_id(different)


def test_config_id_changes_with_settings():
    first = SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs")
    second = SolverSettings(ip_range="AA,AQs", oop_range="QQ,JTs")

    assert build_config_id(first) != build_config_id(second)


def test_spot_library_save_current_and_deduplicates():
    payload = {
        "situation": situation_data(),
        "settings": SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json"),
        "analysis": analysis().model_dump(mode="json"),
        "solver_kind": "texas_solver",
        "config_name": "test",
    }

    first = client.post("/spot-library/save-current", json=payload)
    second = client.post("/spot-library/save-current", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["spot"]["spot_id"] == second.json()["spot"]["spot_id"]
    assert first.json()["config"]["config_id"] == second.json()["config"]["config_id"]
    assert first.json()["solution"]["solution_id"] == second.json()["solution"]["solution_id"]


def test_spot_library_list_endpoints_return_saved_solution():
    payload = {
        "situation": situation_data(),
        "settings": SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json"),
        "analysis": analysis().model_dump(mode="json"),
    }
    saved = client.post("/spot-library/save-current", json=payload).json()

    spots = client.get("/spot-library/spots")
    configs = client.get("/spot-library/configs")
    solutions = client.get("/spot-library/solutions")
    solution = client.get(f"/spot-library/solutions/{saved['solution']['solution_id']}")

    assert spots.status_code == 200
    assert configs.status_code == 200
    assert solutions.status_code == 200
    assert solution.status_code == 200
    assert solutions.json()[0]["solution_id"] == saved["solution"]["solution_id"]
