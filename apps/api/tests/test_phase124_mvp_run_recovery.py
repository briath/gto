from datetime import datetime, timedelta
import json
import os
import subprocess
import sys

from fastapi.testclient import TestClient

from app.core.mvp_run_jobs import recover_stuck_mvp_run_jobs, run_queued_mvp_run_jobs
from app.db.repositories import create_mvp_run_job, get_mvp_run_job, mark_mvp_run_done, mark_mvp_run_failed
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _create_run(status: str = "queued") -> int:
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=124000,
            max_chunks=1,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        if status == "running":
            run.status = "running"
            run.started_at = datetime.utcnow() - timedelta(seconds=600)
        elif status == "done":
            mark_mvp_run_done(db, run, "{}", processed=0, done_delta=0, failed_delta=0, stopped_reason="test")
            return run.id
        elif status == "failed":
            mark_mvp_run_failed(db, run, "test failure")
            return run.id
        db.commit()
        return run.id


def _expire_claim(run_id: int, *, worker: str = "phase124-worker") -> None:
    with SessionLocal() as db:
        run = get_mvp_run_job(db, run_id)
        assert run is not None
        stale = datetime.utcnow() - timedelta(seconds=600)
        run.claimed_by = worker
        run.claimed_at = stale
        run.heartbeat_at = stale
        run.claim_expires_at = datetime.utcnow() - timedelta(seconds=60)
        db.commit()


def test_recovery_dry_run_does_not_change_expired_queued_claim():
    run_id = _create_run()
    _expire_claim(run_id)

    with SessionLocal() as db:
        response = recover_stuck_mvp_run_jobs(db, dry_run=True, max_age_seconds=300, limit=10)
        run = get_mvp_run_job(db, run_id)

    assert response.selected_count == 1
    assert response.recovered_count == 0
    assert response.items[0].action == "preview_clear_claim"
    assert run is not None
    assert run.claimed_by == "phase124-worker"


def test_recovery_apply_clears_expired_queued_claim_without_incrementing_attempts():
    run_id = _create_run()
    _expire_claim(run_id)

    with SessionLocal() as db:
        before = get_mvp_run_job(db, run_id)
        before_attempts = before.attempt_count
        response = recover_stuck_mvp_run_jobs(db, dry_run=False, max_age_seconds=300, limit=10)
        run = get_mvp_run_job(db, run_id)

    assert response.selected_count == 1
    assert response.recovered_count == 1
    assert run.status == "queued"
    assert run.claimed_by is None
    assert run.attempt_count == before_attempts


def test_recovery_requeues_expired_running_job():
    run_id = _create_run(status="running")
    _expire_claim(run_id)

    with SessionLocal() as db:
        response = recover_stuck_mvp_run_jobs(db, dry_run=False, max_age_seconds=300, limit=10)
        run = get_mvp_run_job(db, run_id)

    assert response.recovered_count == 1
    assert response.items[0].action == "requeue_running"
    assert run.status == "queued"
    assert run.claimed_by is None
    assert "Recovered stuck MVP run job" in run.error


def test_recovery_ignores_done_and_failed_jobs():
    done_id = _create_run(status="done")
    failed_id = _create_run(status="failed")
    _expire_claim(done_id)
    _expire_claim(failed_id)

    with SessionLocal() as db:
        response = recover_stuck_mvp_run_jobs(db, dry_run=False, max_age_seconds=300, limit=10)

    assert response.selected_count == 0
    assert response.recovered_count == 0


def test_recovery_endpoint_works_before_run_id_route():
    run_id = _create_run()
    _expire_claim(run_id)

    response = client.post("/mvp/run-jobs/recover-stuck", json={"dry_run": True, "max_age_seconds": 300, "limit": 10})

    assert response.status_code == 200
    body = response.json()
    assert body["selected_count"] == 1
    assert body["items"][0]["run_id"] == run_id


def test_worker_startup_recovery_runs_before_claiming_jobs():
    run_id = _create_run(status="running")
    _expire_claim(run_id)

    with SessionLocal() as db:
        summary = run_queued_mvp_run_jobs(db, max_jobs=1, worker_id="phase124-worker")

    assert summary.recovered_count == 1
    assert summary.picked_count == 1


def test_cli_recovery_dry_run_json_smoke(tmp_path):
    db_path = tmp_path / "phase124_cli.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_path}"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_mvp_run_worker.py",
            "--recover-stuck",
            "--recover-dry-run",
            "--json",
        ],
        cwd=os.getcwd(),
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["recovery"]["dry_run"] is True
    assert payload["recovery"]["selected_count"] == 0
