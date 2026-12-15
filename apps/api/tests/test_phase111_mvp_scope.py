from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _situation(stack_a=40, stack_b=36, street="flop", board_cards=None, positions=None):
    positions = positions or ["BTN", "BB"]
    return {
        "hero_cards": ["Ah", "Kh"],
        "board_cards": board_cards or ["As", "7d", "2c"],
        "players": [
            {"seat": 0, "stack": stack_a, "is_active": True, "position": positions[0]},
            {"seat": 1, "stack": stack_b, "is_active": True, "position": positions[1]},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1,
        "ante": 0,
        "pot_size": 6.5,
        "current_bet": 0,
        "street": street,
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def _payload(situation):
    return {"situation": situation, "settings": SolverSettings().model_dump(mode="json")}


def test_mvp_check_accepts_btn_vs_bb_flop_30bb_bucket():
    response = client.post("/mvp/check-situation", json=_payload(_situation(stack_a=32, stack_b=30)))

    assert response.status_code == 200
    body = response.json()
    assert body["scope_id"] == "mvp_btn_bb_srp_flop_30_40bb_v1"
    assert body["in_scope"] is True
    assert body["exact_gto_allowed"] is True
    assert body["derived"]["stack_bucket"] == 30
    assert body["blocking_reasons"] == []


def test_mvp_check_accepts_btn_vs_bb_flop_40bb_bucket():
    response = client.post("/mvp/check-situation", json=_payload(_situation(stack_a=42, stack_b=40)))

    assert response.status_code == 200
    body = response.json()
    assert body["in_scope"] is True
    assert body["derived"]["stack_bucket"] == 40


def test_mvp_check_rejects_turn_spot():
    situation = _situation(street="turn", board_cards=["As", "7d", "2c", "Td"])

    response = client.post("/mvp/check-situation", json=_payload(situation))

    assert response.status_code == 200
    body = response.json()
    assert body["in_scope"] is False
    assert any("flop" in reason for reason in body["blocking_reasons"])


def test_mvp_check_rejects_non_btn_vs_bb_position_family():
    situation = _situation(positions=["CO", "BTN"])
    situation["button_seat"] = 1

    response = client.post("/mvp/check-situation", json=_payload(situation))

    assert response.status_code == 200
    body = response.json()
    assert body["in_scope"] is False
    assert any("BTN vs BB" in reason for reason in body["blocking_reasons"])


def test_mvp_readiness_reports_scope_and_quality_rules():
    response = client.get("/mvp/readiness")

    assert response.status_code == 200
    body = response.json()
    assert body["scope_id"] == "mvp_btn_bb_srp_flop_30_40bb_v1"
    assert body["quality_rules"]["ev_source"] == "texas_solver_action_evs"
    assert "mvp_exact_ready_solution_records" in body["coverage"]
    assert body["known_gaps"]
    assert body["recommendation"]
