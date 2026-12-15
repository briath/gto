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


def _create_config(solver_kind="fake_external_solver") -> str:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase120", solver_kind, None)
        return config.config_id


def _create_mvp_batch(max_cells=2, hands_per_cell=2) -> int:
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 120 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": hands_per_cell,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _non_mvp_situation() -> PokerSituation:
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


def _create_non_mvp_batch() -> int:
    config_id = _create_config()
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, _non_mvp_situation())
        batch = create_batch_solve_job(db, "Phase 120 non MVP", [spot.spot_id], config_id, True)
        return batch.id


def _create_run(batch_id: int, start_immediately=False):
    return client.post(
        "/mvp/run-jobs",
        json={
            "batch_id": batch_id,
            "max_chunks": 2,
            "max_items_per_chunk": 1,
            "retry_failed": False,
            "stop_on_error": False,
            "stop_when_queue_empty": True,
            "start_immediately": start_immediately,
        },
    )


def test_mvp_run_job_can_be_created_and_read():
    batch_id = _create_mvp_batch()

    response = _create_run(batch_id)

    assert response.status_code == 200
    body = response.json()
    run_id = body["run"]["id"]
    assert body["run"]["status"] == "queued"
    assert body["result"] is None

    read_response = client.get(f"/mvp/run-jobs/{run_id}")
    assert read_response.status_code == 200
    assert read_response.json()["run"]["id"] == run_id


def test_mvp_run_job_start_immediately_executes_and_stores_result():
    batch_id = _create_mvp_batch()

    response = _create_run(batch_id, start_immediately=True)

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "done"
    assert body["run"]["total_processed_count"] <= 2
    assert body["result"]["total_processed_count"] == body["run"]["total_processed_count"]
    assert body["result"]["coverage_after"]["coverage_percent"] >= body["result"]["coverage_before"]["coverage_percent"]


def test_mvp_run_job_execute_queued_job_once():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id).json()["run"]["id"]

    executed = client.post(f"/mvp/run-jobs/{run_id}/execute")
    executed_again = client.post(f"/mvp/run-jobs/{run_id}/execute")

    assert executed.status_code == 200
    assert executed.json()["run"]["status"] == "done"
    assert executed.json()["result"] is not None
    assert executed_again.status_code == 200
    assert executed_again.json()["run"]["status"] == "done"
    assert executed_again.json()["warnings"]


def test_mvp_run_job_non_mvp_batch_fails_job():
    batch_id = _create_non_mvp_batch()

    response = _create_run(batch_id, start_immediately=True)

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "failed"
    assert body["run"]["error"]
    assert body["result"] is None


def test_mvp_run_job_list_and_cancel_queued_job():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id).json()["run"]["id"]

    listed = client.get("/mvp/run-jobs?limit=10")
    cancelled = client.post(f"/mvp/run-jobs/{run_id}/cancel")

    assert listed.status_code == 200
    assert any(item["id"] == run_id for item in listed.json()["runs"])
    assert cancelled.status_code == 200
    assert cancelled.json()["run"]["status"] == "cancelled"


def test_mvp_run_job_missing_resources_return_404():
    create_response = client.post("/mvp/run-jobs", json={"batch_id": 999999})
    read_response = client.get("/mvp/run-jobs/999999")

    assert create_response.status_code == 404
    assert read_response.status_code == 404
