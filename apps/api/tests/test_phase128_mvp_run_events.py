from __future__ import annotations

from datetime import datetime, timedelta

from fastapi.testclient import TestClient

import app.core.mvp_run_jobs as mvp_run_jobs
from app.core.mvp_run_jobs import recover_stuck_mvp_run_jobs, run_queued_mvp_run_jobs
from app.db.repositories import (
    claim_next_mvp_run_job,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    get_mvp_run_job,
    list_mvp_run_events,
    request_mvp_run_cancel,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase128", "fake_external_solver", None).config_id


def _create_mvp_batch(max_cells: int = 2) -> int:
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": _create_config(),
            "name": "Phase 128 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_run(batch_id: int = 128000, *, max_chunks: int = 1) -> int:
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=batch_id,
            max_chunks=max_chunks,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        return run.id


def _event_types(run_id: int) -> list[str]:
    with SessionLocal() as db:
        return [event.event_type for event in list_mvp_run_events(db, run_id)]


def test_create_run_job_writes_created_event_with_metadata():
    run_id = _create_run()

    response = client.get(f"/mvp/run-jobs/{run_id}/events")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert body["events"][0]["event_type"] == "created"
    assert body["events"][0]["metadata"]["max_chunks"] == 1


def test_worker_lifecycle_writes_claim_started_progress_done_events():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id, max_chunks=1)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase128-worker")

    assert summary.done_count == 1
    types = _event_types(run_id)
    assert "created" in types
    assert "claimed" in types
    assert "started" in types
    assert "progress" in types
    assert "done" in types

    recent = client.get("/mvp/run-events?limit=10")
    assert recent.status_code == 200
    assert any(event["run_id"] == run_id and event["event_type"] == "done" for event in recent.json()["events"])


def test_cancel_running_writes_cancel_requested_and_cancelled_events(monkeypatch):
    batch_id = _create_mvp_batch(max_cells=3)
    run_id = _create_run(batch_id, max_chunks=3)
    original_run_batch_solve = mvp_run_jobs.run_batch_solve
    calls = {"count": 0}

    def run_and_cancel(db, batch_id_arg, request, worker_id):
        result = original_run_batch_solve(db, batch_id_arg, request, worker_id)
        calls["count"] += 1
        if calls["count"] == 1:
            request_mvp_run_cancel(db, get_mvp_run_job(db, run_id), requested_by="phase128", reason="audit cancel")
        return result

    monkeypatch.setattr(mvp_run_jobs, "run_batch_solve", run_and_cancel)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase128-cancel")

    assert summary.cancelled_count == 1
    types = _event_types(run_id)
    assert "cancel_requested" in types
    assert "cancelled" in types


def test_recovery_writes_recovered_event():
    run_id = _create_run()
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "phase128-stale", lease_seconds=120)
        assert run.id == run_id
        run.claim_expires_at = datetime.utcnow() - timedelta(seconds=60)
        db.commit()
        response = recover_stuck_mvp_run_jobs(db, dry_run=False, max_age_seconds=300, limit=10)

    assert response.recovered_count == 1
    assert "recovered" in _event_types(run_id)


def test_recent_events_filter_by_event_type():
    batch_id = _create_mvp_batch()
    run_id = _create_run(batch_id, max_chunks=1)
    with SessionLocal() as db:
        run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase128-filter")

    response = client.get("/mvp/run-events?limit=20&event_type=done")

    assert response.status_code == 200
    events = response.json()["events"]
    assert events
    assert all(event["event_type"] == "done" for event in events)
    assert any(event["run_id"] == run_id for event in events)
