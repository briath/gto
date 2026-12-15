from fastapi.testclient import TestClient

import app.core.mvp_run_jobs as mvp_run_jobs
from app.core.mvp_run_jobs import parse_mvp_run_progress, run_queued_mvp_run_jobs
from app.db.repositories import create_mvp_run_job, create_or_get_solver_config_version, get_mvp_run_job, request_mvp_run_cancel
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase127", "fake_external_solver", None).config_id


def _create_mvp_batch(max_cells: int = 3) -> int:
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": _create_config(),
            "name": "Phase 127 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_run(batch_id: int, *, max_chunks: int = 3, max_items_per_chunk: int = 1) -> int:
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


def test_progress_exists_before_first_chunk(monkeypatch):
    batch_id = _create_mvp_batch(max_cells=2)
    run_id = _create_run(batch_id, max_chunks=1)
    original_run_batch_solve = mvp_run_jobs.run_batch_solve
    observed = {}

    def inspect_progress(db, batch_id_arg, request, worker_id):
        run = get_mvp_run_job(db, run_id)
        progress = parse_mvp_run_progress(run)
        observed["current_chunk_index"] = progress.current_chunk_index
        observed["processed_chunks_count"] = progress.processed_chunks_count
        observed["last_note"] = progress.last_note
        return original_run_batch_solve(db, batch_id_arg, request, worker_id)

    monkeypatch.setattr(mvp_run_jobs, "run_batch_solve", inspect_progress)

    with SessionLocal() as db:
        run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase127-before")

    assert observed["current_chunk_index"] == 1
    assert observed["processed_chunks_count"] == 0
    assert observed["last_note"] == "Starting chunk 1."


def test_progress_updates_after_chunks_and_read_endpoint_contains_snapshot():
    batch_id = _create_mvp_batch(max_cells=3)
    run_id = _create_run(batch_id, max_chunks=2)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase127-worker")
        run = get_mvp_run_job(db, run_id)
        progress = parse_mvp_run_progress(run)

    assert summary.done_count == 1
    assert progress is not None
    assert progress.run_id == run_id
    assert progress.processed_chunks_count >= 1
    assert progress.total_processed_count == run.total_processed_count
    assert run.last_progress_at is not None
    assert run.current_chunk_index == progress.current_chunk_index

    read_response = client.get(f"/mvp/run-jobs/{run_id}")
    progress_response = client.get(f"/mvp/run-jobs/{run_id}/progress")
    list_response = client.get("/mvp/run-jobs?limit=10")

    assert read_response.status_code == 200
    assert progress_response.status_code == 200
    assert read_response.json()["run"]["progress"]["run_id"] == run_id
    assert progress_response.json()["run_id"] == run_id
    listed = [item for item in list_response.json()["runs"] if item["id"] == run_id][0]
    assert listed["last_progress_at"] is not None
    assert listed["processed_chunks_count"] >= 1


def test_cancelled_run_keeps_last_progress_snapshot(monkeypatch):
    batch_id = _create_mvp_batch(max_cells=4)
    run_id = _create_run(batch_id, max_chunks=5)
    original_run_batch_solve = mvp_run_jobs.run_batch_solve
    calls = {"count": 0}

    def run_and_cancel(db, batch_id_arg, request, worker_id):
        result = original_run_batch_solve(db, batch_id_arg, request, worker_id)
        calls["count"] += 1
        if calls["count"] == 1:
            request_mvp_run_cancel(db, get_mvp_run_job(db, run_id), requested_by="phase127")
        return result

    monkeypatch.setattr(mvp_run_jobs, "run_batch_solve", run_and_cancel)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase127-cancel")
        run = get_mvp_run_job(db, run_id)
        progress = parse_mvp_run_progress(run)

    assert summary.cancelled_count == 1
    assert run.status == "cancelled"
    assert progress is not None
    assert progress.stopped_reason == "cancel_requested"
    assert progress.processed_chunks_count == 1
    assert progress.last_chunk is not None
    assert progress.last_chunk.note == "MVP run job cancellation was requested after this chunk."
