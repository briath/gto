from app.core.board_texture import classify_board_texture
from app.core.normalization import build_cache_key, bucket_to_nearest, normalize_situation
from app.main import app
from app.models.schemas import PokerSituation
from app.solvers.mock_solver import MockSolverAdapter
from fastapi.testclient import TestClient


client = TestClient(app)


def situation_data(**overrides):
    data = {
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
        "action_history": [
            {
                "player_seat": 1,
                "street": "flop",
                "action_type": "check",
                "amount": 0,
            }
        ],
    }
    data.update(overrides)
    return data


def test_board_texture_classifier():
    assert classify_board_texture(["Qh", "7s", "3d"]).texture_key == "Q-high-rainbow-unpaired-lowconn"
    assert classify_board_texture(["Ts", "9s", "8d"]).texture_key == "T-high-twotone-unpaired-highconn"
    assert classify_board_texture(["Ah", "Ad", "7c"]).texture_key == "A-high-rainbow-paired-lowconn"


def test_bucket_rounding():
    assert bucket_to_nearest(6.49, 0.25) == 6.5
    assert bucket_to_nearest(31.8, 1.0) == 32.0


def test_normalized_cache_key_stable_for_board_order():
    first = PokerSituation.model_validate(situation_data(board_cards=["Qh", "7s", "3d"]))
    second = PokerSituation.model_validate(situation_data(board_cards=["3d", "Qh", "7s"]))

    assert normalize_situation(first).board_cards_sorted == normalize_situation(second).board_cards_sorted
    assert build_cache_key(first) == build_cache_key(second)


def test_different_action_history_changes_cache_key():
    first = PokerSituation.model_validate(situation_data())
    second = PokerSituation.model_validate(
        situation_data(
            current_bet=3.25,
            action_history=[
                {
                    "player_seat": 1,
                    "street": "flop",
                    "action_type": "bet",
                    "amount": 3.25,
                }
            ],
        )
    )

    assert build_cache_key(first) != build_cache_key(second)


def test_first_analysis_uses_mock_second_uses_cache():
    first = client.post("/analyze-decision", json=situation_data())
    second = client.post("/analyze-decision", json=situation_data())

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["source"] == "mock"
    assert second.json()["source"] == "cache"
    assert first.json()["recommended_action"] == second.json()["recommended_action"]


def test_solve_job_created_and_listed():
    created = client.post(
        "/solve-jobs",
        json={"situation": situation_data(), "solver_name": "mock_solver"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["id"] > 0
    assert body["status"] == "queued"
    assert body["solver_name"] == "mock_solver"

    fetched = client.get(f"/solve-jobs/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]

    listed = client.get("/solve-jobs")
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_solve_job_not_found():
    response = client.get("/solve-jobs/9999")

    assert response.status_code == 404


def test_mock_solver_can_solve_heads_up_and_rejects_multiway():
    solver = MockSolverAdapter()
    heads_up = PokerSituation.model_validate(situation_data())
    multiway = PokerSituation.model_validate(
        situation_data(
            players=[
                {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
                {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
                {"seat": 2, "stack": 22.0, "is_active": True, "position": "SB"},
            ]
        )
    )

    assert solver.can_solve(heads_up) is True
    assert solver.can_solve(multiway) is False

