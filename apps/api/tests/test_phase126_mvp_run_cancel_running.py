import json

from fastapi.testclient import TestClient

import app.core.mvp_run_jobs as mvp_run_jobs
from app.core.mvp_run_jobs import parse_mvp_run_result, run_queued_mvp_run_jobs
from app.db.repositories import (
    claim_next_mvp_run_job,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    get_mvp_run_job,
    mark_mvp_run_done,
    mark_mvp_run_failed,
    request_mvp_run_cancel,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase126", "fake_external_solver", None).config_id


def _create_mvp_batch(max_cells: int = 3) -> int:
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": _create_config(),
            "name": "Phase 126 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_run(batch_id: int = 126000, *, max_chunks: int = 3, max_items_per_chunk: int = 1) -> int:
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


def test_cancel_queued_job_marks_cancelled_and_clears_claim():
    run_id = _create_run()

    response = client.post(f"/mvp/run-jobs/{run_id}/cancel", json={"requested_by": "test", "reason": "wrong batch"})

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "cancelled"
    assert body["run"]["stopped_reason"] == "cancelled_before_execution"
    assert body["run"]["claimed_by"] is None
    assert body["run"]["cancel_requested"] is True
    assert body["run"]["cancel_requested_by"] == "test"
    assert body["run"]["cancel_reason"] == "wrong batch"


def test_cancel_running_job_sets_request_without_immediate_status_change():
    run_id = _create_run()
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "running-worker")
        assert run.id == run_id
        run.status = "running"
        db.commit()

    response = client.post(f"/mvp/run-jobs/{run_id}/cancel", json={"requested_by": "operator"})

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "running"
    assert body["run"]["cancel_requested"] is True
    assert body["run"]["cancel_requested_by"] == "operator"
    assert "worker will stop" in body["next_step"]


def test_worker_stops_after_cancel_request_and_saves_partial_result(monkeypatch):
    batch_id = _create_mvp_batch(max_cells=4)
    run_id = _create_run(batch_id, max_chunks=5, max_items_per_chunk=1)
    original_run_batch_solve = mvp_run_jobs.run_batch_solve
    calls = {"count": 0}

    def run_and_request_cancel(db, batch_id_arg, request, worker_id):
        result = original_run_batch_solve(db, batch_id_arg, request, worker_id)
        calls["count"] += 1
        if calls["count"] == 1:
            run = get_mvp_run_job(db, run_id)
            request_mvp_run_cancel(db, run, requested_by="test", reason="stop after first chunk")
        return result

    monkeypatch.setattr(mvp_run_jobs, "run_batch_solve", run_and_request_cancel)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase126-worker")
        run = get_mvp_run_job(db, run_id)
        parsed = parse_mvp_run_result(run.result_json)

    assert summary.cancelled_count == 1
    assert summary.done_count == 0
    assert run.status == "cancelled"
    assert run.claimed_by is None
    assert run.stopped_reason == "cancel_requested"
    assert run.total_processed_count == 1
    assert parsed is not None
    assert parsed.stopped_reason == "cancel_requested"
    assert len(parsed.iterations) == 1
    assert parsed.iterations[0].stopped_after_iteration is True


def test_done_and_failed_jobs_are_not_changed_by_cancel():
    done_id = _create_run()
    failed_id = _create_run()
    with SessionLocal() as db:
        done = get_mvp_run_job(db, done_id)
        failed = get_mvp_run_job(db, failed_id)
        mark_mvp_run_done(db, done, json.dumps({}), processed=0, done_delta=0, failed_delta=0, stopped_reason="test")
        mark_mvp_run_failed(db, failed, "test failure")

    done_response = client.post(f"/mvp/run-jobs/{done_id}/cancel")
    failed_response = client.post(f"/mvp/run-jobs/{failed_id}/cancel")

    assert done_response.status_code == 200
    assert failed_response.status_code == 200
    assert done_response.json()["run"]["status"] == "done"
    assert failed_response.json()["run"]["status"] == "failed"
    assert done_response.json()["run"]["cancel_requested"] is False
    assert failed_response.json()["run"]["cancel_requested"] is False
