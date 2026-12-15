import json
import subprocess
import sys

from fastapi.testclient import TestClient

from app.core.state import calculate_effective_stack
from app.main import app
from app.models.schemas import PokerSituation
from app.solvers.external_solver import ExternalSolverAdapter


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


def test_solver_capability_hu_flop_true():
    response = client.post("/solver/capability", json=situation_data())

    assert response.status_code == 200
    body = response.json()
    assert body["can_solve"] is True
    assert body["solver_name"] == "fake_external_solver"


def test_solver_capability_multiway_false():
    data = situation_data(
        players=[
            {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
            {"seat": 2, "stack": 20.0, "is_active": True, "position": "SB"},
        ]
    )
    response = client.post("/solver/capability", json=data)

    assert response.status_code == 200
    assert response.json()["can_solve"] is False


def test_solver_capability_turn_true():
    response = client.post(
        "/solver/capability",
        json=situation_data(street="turn", board_cards=["Qh", "7s", "3d", "2c"]),
    )

    assert response.status_code == 200
    assert response.json()["can_solve"] is True


def test_build_solver_input():
    situation = PokerSituation.model_validate(situation_data())
    adapter = ExternalSolverAdapter()

    solver_input = adapter.build_input(situation)

    assert solver_input.game == "NLHE"
    assert solver_input.mode == "chipEV"
    assert solver_input.street == "flop"
    assert solver_input.board_cards == ["Qh", "7s", "3d"]
    assert solver_input.effective_stack == calculate_effective_stack(situation)
    assert solver_input.ranges["ip_range"]
    assert solver_input.bet_tree.bet_sizes == [0.33, 0.75]


def test_fake_solver_cli_returns_json(tmp_path):
    situation = PokerSituation.model_validate(situation_data())
    adapter = ExternalSolverAdapter()
    solver_input = adapter.build_input(situation)
    input_path = tmp_path / "input.json"
    input_path.write_text(solver_input.model_dump_json(), encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "apps/api/solver_bins/fake_solver.py", str(input_path)],
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["node_id"] == "root"
    assert payload["actions"]


def test_external_solver_adapter_returns_solver_analysis():
    situation = PokerSituation.model_validate(situation_data())
    adapter = ExternalSolverAdapter()

    analysis = adapter.solve(situation)

    assert analysis.source == "solver"
    assert analysis.action_evaluations
    assert analysis.recommended_action.ev_bb == max(item.ev_bb for item in analysis.action_evaluations)


def test_run_solve_job_done_and_solver_result_overwrites_mock_cache():
    first = client.post("/analyze-decision", json=situation_data())
    assert first.status_code == 200
    assert first.json()["source"] == "mock"

    created = client.post("/solve-jobs", json={"situation": situation_data(), "solver_name": "fake_external_solver"})
    assert created.status_code == 200

    ran = client.post(f"/solve-jobs/{created.json()['id']}/run")
    assert ran.status_code == 200
    assert ran.json()["status"] == "done"

    cached = client.post("/analyze-decision", json=situation_data())
    assert cached.status_code == 200
    body = cached.json()
    assert body["source"] == "cache"
    assert "внешнего solver adapter" in body["explanation"]


def test_run_solve_job_done_on_turn_scope():
    created = client.post(
        "/solve-jobs",
        json={
            "situation": situation_data(
                street="turn",
                board_cards=["Qh", "7s", "3d", "2c"],
            ),
            "solver_name": "fake_external_solver",
        },
    )
    assert created.status_code == 200

    ran = client.post(f"/solve-jobs/{created.json()['id']}/run")

    assert ran.status_code == 200
    assert ran.json()["status"] == "done"
