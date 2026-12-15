from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.core.mvp_run_jobs import recover_stuck_mvp_run_jobs, run_queued_mvp_run_jobs
from app.db.repositories import (
    claim_next_mvp_run_job,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    get_mvp_run_job,
    get_mvp_worker_status,
    renew_mvp_run_claim_for_worker,
    upsert_mvp_worker_status,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase125", "fake_external_solver", None).config_id


def _create_mvp_batch() -> int:
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 125 MVP batch",
            "max_cells": 2,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_run(batch_id: int, *, max_chunks: int = 2, max_items_per_chunk: int = 1) -> int:
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=batch_id,
            max_chunks=max_chunks,
            max_items_per_chunk=max_items_per_chunk,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        return run.id


def test_worker_renews_run_claim_during_multi_chunk_execution():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id)
    with SessionLocal() as db:
        upsert_mvp_worker_status(db, worker_id="phase125-worker", status="running")
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase125-worker")
        run = get_mvp_run_job(db, run_id)
        worker = get_mvp_worker_status(db, "phase125-worker")

    assert summary.done_count == 1
    assert summary.heartbeat_renewal_count >= 3
    assert run.status == "done"
    assert run.claimed_by is None
    assert worker.last_run_job_id == run_id
    assert worker.last_heartbeat_at is not None


def test_renew_claim_for_worker_rejects_lost_ownership():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id, max_chunks=1)
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "owner-a", lease_seconds=120)
        run.status = "running"
        db.commit()
        try:
            renew_mvp_run_claim_for_worker(db, run_id, "owner-b", lease_seconds=120)
        except RuntimeError as exc:
            message = str(exc)
        else:
            message = ""

    assert "owner-a" in message
    assert "owner-b" in message


def test_recovery_does_not_touch_live_running_heartbeat():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id, max_chunks=1)
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "live-worker", lease_seconds=120)
        run.status = "running"
        run.started_at = datetime.utcnow() - timedelta(seconds=600)
        db.commit()
        response = recover_stuck_mvp_run_jobs(db, dry_run=False, max_age_seconds=300, limit=10)
        refreshed = get_mvp_run_job(db, run_id)

    assert response.selected_count == 0
    assert refreshed.status == "running"
    assert refreshed.claimed_by == "live-worker"


def test_worker_json_summary_contains_heartbeat_renewal_count():
    batch_id = _create_mvp_batch()
    _create_run(batch_id, max_chunks=1)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase125-json")
        payload = summary.to_dict()

    assert payload["heartbeat_renewal_count"] >= 1
    assert "recovered_count" in payload
