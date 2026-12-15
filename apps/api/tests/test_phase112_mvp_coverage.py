from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, DerivedMetrics, LegalAction, LegalActionType, PokerSituation, SolverSettings, Verdict


client = TestClient(app)


def _situation(stack_a=32, stack_b=30, positions=None):
    positions = positions or ["BTN", "BB"]
    return {
        "hero_cards": ["Ah", "Kh"],
        "board_cards": ["As", "7d", "2c"],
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
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def _analysis():
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=2.15,
        label="Bet 2.15",
        ev_bb=1.2,
        profitability_percent=65,
        frequency_percent=55,
        verdict=Verdict.BEST,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[
            LegalAction(action_type=LegalActionType.CHECK, amount=0, label="Check"),
            LegalAction(action_type=LegalActionType.BET, amount=2.15, label="Bet 2.15"),
        ],
        action_evaluations=[action],
        metrics=DerivedMetrics(
            effective_stack=30,
            hero_stack_bb=32,
            pot_bb=6.5,
            spr=4.6,
            amount_to_call=0,
            pot_odds=None,
            min_raise=1,
        ),
        confidence=0.9,
        explanation="phase112 exact-ready",
        metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
    )


def _create_config(solver_kind="texas_solver"):
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(), "phase112", solver_kind, None).config_id


def _save_spot(payload):
    with SessionLocal() as db:
        return create_or_get_spot_definition(db, PokerSituation.model_validate(payload)).spot_id


def _save_exact_solution(payload):
    with SessionLocal() as db:
        situation = PokerSituation.model_validate(payload)
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(db, SolverSettings(), "phase112", "texas_solver", None)
        solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, _analysis())
        return spot.spot_id, solution.solution_id


def test_mvp_coverage_empty_database_is_zero_percent():
    response = client.get("/mvp/coverage")

    assert response.status_code == 200
    body = response.json()
    assert body["total_target_cells"] > 0
    assert body["covered_cells"] == 0
    assert body["exact_ready_cells"] == 0
    assert body["coverage_percent"] == 0
    assert body["top_missing_cells"]


def test_mvp_coverage_counts_saved_mvp_spot():
    _save_spot(_situation())

    response = client.get("/mvp/coverage")

    assert response.status_code == 200
    body = response.json()
    assert body["covered_cells"] >= 1
    assert body["exact_ready_cells"] == 0
    assert any(cell["status"] == "has_spot" for cell in body["cells"])


def test_mvp_coverage_counts_exact_ready_solution():
    _save_exact_solution(_situation())

    response = client.get("/mvp/coverage")

    assert response.status_code == 200
    body = response.json()
    assert body["covered_cells"] >= 1
    assert body["exact_ready_cells"] >= 1
    assert any(cell["status"] == "exact_ready" for cell in body["cells"])


def test_mvp_coverage_ignores_non_mvp_spot():
    _save_spot(_situation(positions=["CO", "BTN"]))

    response = client.get("/mvp/coverage")

    assert response.status_code == 200
    body = response.json()
    assert body["covered_cells"] == 0


def test_mvp_missing_preview_generates_safe_preview_without_persisting():
    config_id = _create_config()

    response = client.post(
        "/mvp/coverage/generate-missing-preview",
        json={"config_id": config_id, "max_cells": 3, "boards_per_cell": 1, "hands_per_cell": 2},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["scope_id"] == "mvp_btn_bb_srp_flop_30_40bb_v1"
    assert body["selected_cells"]
    assert body["generated_count"] > 0
    assert body["new_spot_count"] == body["generated_count"]

    coverage = client.get("/mvp/coverage").json()
    assert coverage["covered_cells"] == 0


def test_mvp_create_missing_pack_persists_mvp_spots():
    config_id = _create_config()

    response = client.post(
        "/mvp/coverage/create-missing-pack",
        json={"config_id": config_id, "name": "Phase 112 missing", "max_cells": 3, "boards_per_cell": 1, "hands_per_cell": 2},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pack"]["position_family"] == "BTN_vs_BB"
    assert body["pack"]["street"] == "flop"
    assert body["items"]
    assert body["generated_count"] == len(body["items"])

    coverage = client.get("/mvp/coverage").json()
    assert coverage["covered_cells"] > 0
