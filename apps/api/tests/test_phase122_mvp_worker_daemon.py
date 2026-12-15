from fastapi.testclient import TestClient

from app.core.mvp_run_jobs import run_mvp_worker_loop
from app.db.repositories import (
    create_batch_solve_job,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    create_or_get_spot_definition,
    get_mvp_worker_status,
    list_mvp_worker_statuses,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import PokerSituation, SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase122", "fake_external_solver", None).config_id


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


def _create_non_mvp_run_job() -> int:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase122", "fake_external_solver", None)
        spot = create_or_get_spot_definition(db, _non_mvp_situation())
        batch = create_batch_solve_job(db, "Phase 122 non MVP", [spot.spot_id], config.config_id, True)
        run = create_mvp_run_job(
            db,
            batch_id=batch.id,
            max_chunks=1,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        return run.id


def test_mvp_worker_loop_without_jobs_writes_heartbeat_and_stops():
    summary = run_mvp_worker_loop(SessionLocal, worker_id="phase122-empty", max_jobs=1, max_loops=1, sleep_seconds=1)

    with SessionLocal() as db:
        worker = get_mvp_worker_status(db, "phase122-empty")

    assert summary.picked_count == 0
    assert worker is not None
    assert worker.status == "stopped"
    assert worker.last_heartbeat_at is not None


def test_mvp_worker_loop_failed_job_updates_worker_counters():
    _create_non_mvp_run_job()

    summary = run_mvp_worker_loop(SessionLocal, worker_id="phase122-failure", max_jobs=1, max_loops=1, stop_on_error=True, sleep_seconds=1)

    with SessionLocal() as db:
        worker = get_mvp_worker_status(db, "phase122-failure")

    assert summary.failed_count == 1
    assert worker is not None
    assert worker.failed_jobs_count == 1
    assert worker.last_error


def test_mvp_workers_api_reports_statuses_and_queued_count():
    _create_non_mvp_run_job()
    run_mvp_worker_loop(SessionLocal, worker_id="phase122-api", max_jobs=1, max_loops=1, sleep_seconds=1)

    response = client.get("/mvp/workers")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert any(worker["worker_id"] == "phase122-api" for worker in body["workers"])
    assert "queued_run_jobs_count" in body


def test_mvp_worker_status_repository_lists_latest():
    run_mvp_worker_loop(SessionLocal, worker_id="phase122-list", max_jobs=1, max_loops=1, sleep_seconds=1)

    with SessionLocal() as db:
        statuses = list_mvp_worker_statuses(db, limit=5)

    assert any(status.worker_id == "phase122-list" for status in statuses)
