from fastapi.testclient import TestClient

from app.db.repositories import (
    create_batch_solve_job,
    create_or_get_solver_config_version,
    create_or_get_spot_definition,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import PokerSituation, SolverSettings


client = TestClient(app)


def _create_config(solver_kind="fake_external_solver"):
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase114", solver_kind, None).config_id


def _create_mvp_batch(max_cells=3, hands_per_cell=2):
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 114 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": hands_per_cell,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()


def _non_mvp_situation():
    return PokerSituation.model_validate(
        {
            "hero_cards": ["Ah", "Kh"],
            "board_cards": ["As", "7d", "2c"],
            "players": [
                {"seat": 0, "stack": 30, "is_active": True, "position": "CO"},
                {"seat": 1, "stack": 30, "is_active": True, "position": "BTN"},
            ],
            "hero_seat": 0,
            "acting_seat": 0,
            "button_seat": 1,
            "small_blind": 0.5,
            "big_blind": 1,
            "ante": 0,
            "pot_size": 6.5,
            "current_bet": 0,
            "street": "flop",
            "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
        }
    )


def _create_non_mvp_batch():
    config_id = _create_config()
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, _non_mvp_situation())
        batch = create_batch_solve_job(db, "Phase 114 non MVP", [spot.spot_id], config_id, True)
        return batch.id


def test_mvp_batch_status_reports_progress_and_scope():
    created = _create_mvp_batch()
    batch_id = created["batch"]["id"]

    response = client.get(f"/mvp/batch/{batch_id}/status")

    assert response.status_code == 200
    body = response.json()
    assert body["scope_id"] == "mvp_btn_bb_srp_flop_30_40bb_v1"
    assert body["pack"]["position_family"] == "BTN_vs_BB"
    assert body["total_count"] == created["batch"]["total_count"]
    assert body["can_continue"] is True
    assert body["next_step"]


def test_mvp_batch_run_chunk_processes_no_more_than_max_items():
    created = _create_mvp_batch(max_cells=4, hands_per_cell=2)
    batch_id = created["batch"]["id"]

    response = client.post(
        f"/mvp/batch/{batch_id}/run-chunk",
        json={"max_items": 1, "retry_failed": False, "stop_on_error": False},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["requested_max_items"] == 1
    assert body["processed_count"] <= 1
    assert body["done_delta"] + body["failed_delta"] <= 1
    assert body["coverage_after"]["coverage_percent"] >= body["coverage_before"]["coverage_percent"]
    assert body["next_step"]


def test_mvp_batch_rejects_non_mvp_batch():
    batch_id = _create_non_mvp_batch()

    status_response = client.get(f"/mvp/batch/{batch_id}/status")
    run_response = client.post(f"/mvp/batch/{batch_id}/run-chunk", json={"max_items": 1})

    assert status_response.status_code == 400
    assert run_response.status_code == 400


def test_mvp_batch_missing_batch_returns_404():
    response = client.get("/mvp/batch/999999/status")

    assert response.status_code == 404
    assert response.json()["detail"] == "Batch not found"


def test_mvp_batch_run_chunk_validates_max_items_limit():
    created = _create_mvp_batch()
    batch_id = created["batch"]["id"]

    response = client.post(f"/mvp/batch/{batch_id}/run-chunk", json={"max_items": 26})

    assert response.status_code == 422
