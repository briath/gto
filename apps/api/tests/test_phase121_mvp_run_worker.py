from fastapi.testclient import TestClient

from app.core.mvp_run_jobs import run_queued_mvp_run_jobs
from app.db.repositories import (
    create_batch_solve_job,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    create_or_get_spot_definition,
    get_mvp_run_job,
    list_queued_mvp_run_jobs,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import PokerSituation, SolverSettings


client = TestClient(app)


def _create_config(solver_kind="fake_external_solver") -> str:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase121", solver_kind, None)
        return config.config_id


def _create_mvp_batch(max_cells=2, hands_per_cell=2) -> int:
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 121 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": hands_per_cell,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_job(batch_id: int, max_chunks=1):
    with SessionLocal() as db:
        return create_mvp_run_job(
            db,
            batch_id=batch_id,
            max_chunks=max_chunks,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        ).id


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
        batch = create_batch_solve_job(db, "Phase 121 non MVP", [spot.spot_id], config_id, True)
        return batch.id


def test_mvp_run_worker_executes_one_queued_job_and_respects_max_jobs():
    batch_id = _create_mvp_batch(max_cells=2, hands_per_cell=2)
    first_run_id = _create_job(batch_id)
    second_run_id = _create_job(batch_id)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1)
        first = get_mvp_run_job(db, first_run_id)
        second = get_mvp_run_job(db, second_run_id)

    assert summary.picked_count == 1
    assert summary.done_count == 1
    assert first.status == "done"
    assert second.status == "queued"


def test_mvp_run_worker_no_queued_jobs_is_noop():
    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=3)

    assert summary.picked_count == 0
    assert summary.done_count == 0
    assert summary.failed_count == 0


def test_mvp_run_worker_stop_on_error_leaves_later_jobs_queued():
    failed_run_id = _create_job(_create_non_mvp_batch())
    later_run_id = _create_job(_create_mvp_batch())

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=2, stop_on_error=True)
        failed = get_mvp_run_job(db, failed_run_id)
        later = get_mvp_run_job(db, later_run_id)

    assert summary.failed_count == 1
    assert failed.status == "failed"
    assert later.status == "queued"


def test_mvp_run_worker_api_execute_still_uses_service_path():
    run_id = _create_job(_create_mvp_batch())

    response = client.post(f"/mvp/run-jobs/{run_id}/execute")

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "done"
    assert body["result"] is not None


def test_mvp_run_worker_lists_queued_jobs_oldest_first():
    batch_id = _create_mvp_batch()
    first_run_id = _create_job(batch_id)
    second_run_id = _create_job(batch_id)

    with SessionLocal() as db:
        queued = list_queued_mvp_run_jobs(db, limit=2)

    assert [run.id for run in queued] == [first_run_id, second_run_id]
