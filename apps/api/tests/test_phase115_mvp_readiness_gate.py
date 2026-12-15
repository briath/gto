from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, DerivedMetrics, LegalAction, LegalActionType, PokerSituation, SolverSettings, Verdict


client = TestClient(app)


def _situation():
    return {
        "hero_cards": ["Ah", "Kh"],
        "board_cards": ["As", "7d", "2c"],
        "players": [
            {"seat": 0, "stack": 32, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 30, "is_active": True, "position": "BB"},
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
        explanation="phase115 gate solution",
        metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
    )


def _create_config(solver_kind="texas_solver"):
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase115", solver_kind, None).config_id


def _save_solution(solver_kind="texas_solver"):
    with SessionLocal() as db:
        situation = PokerSituation.model_validate(_situation())
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase115", solver_kind, None)
        solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, _analysis())
        return spot.spot_id, solution.solution_id


def _create_mvp_batch():
    config_id = _create_config("fake_external_solver")
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 115 backlog",
            "max_cells": 2,
            "boards_per_cell": 1,
            "hands_per_cell": 1,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def test_mvp_gate_empty_database_is_blocked():
    response = client.get("/mvp/gate")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "blocked"
    assert body["can_use_for_study"] is False
    assert body["can_label_as_gto_like_mvp"] is False
    assert body["blocking_reasons"]
    assert any(check["name"] == "coverage_exists" and check["status"] == "fail" for check in body["checks"])


def test_mvp_gate_reports_batch_backlog_warning():
    _create_mvp_batch()

    response = client.get("/mvp/gate")

    assert response.status_code == 200
    body = response.json()
    backlog_check = next(check for check in body["checks"] if check["name"] == "batch_backlog")
    assert backlog_check["status"] == "warning"
    assert body["batch_backlog"]["queued_count"] > 0
    assert body["next_actions"]


def test_mvp_gate_blocks_fake_only_solved_data():
    _save_solution("fake_external_solver")

    response = client.get("/mvp/gate")

    assert response.status_code == 200
    body = response.json()
    real_check = next(check for check in body["checks"] if check["name"] == "real_solver_source")
    assert body["status"] == "blocked"
    assert real_check["status"] == "fail"
    assert body["can_label_as_gto_like_mvp"] is False


def test_mvp_gate_exact_ready_solution_improves_score_and_allows_study():
    empty_score = client.get("/mvp/gate").json()["score"]
    _save_solution("texas_solver")

    response = client.get("/mvp/gate")

    assert response.status_code == 200
    body = response.json()
    assert body["score"] > empty_score
    assert body["can_use_for_study"] is True
    assert body["exact_ready_percent"] > 0
    assert any(check["name"] == "exact_ready_exists" and check["status"] == "pass" for check in body["checks"])


def test_mvp_gate_coexists_with_readiness_coverage_and_advice():
    _save_solution("texas_solver")

    gate = client.get("/mvp/gate")
    readiness = client.get("/mvp/readiness")
    coverage = client.get("/mvp/coverage")
    advice = client.post(
        "/decision/advice",
        json={
            "situation": _situation(),
            "settings": SolverSettings(max_iteration=5).model_dump(mode="json"),
            "solver_kind": "texas_solver",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )

    assert gate.status_code == 200
    assert readiness.status_code == 200
    assert coverage.status_code == 200
    assert advice.status_code == 200
    assert gate.json()["checks"]
    assert advice.json()["status"] == "ready"
