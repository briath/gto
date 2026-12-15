from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.core.mvp_worker_alerts import build_mvp_worker_alerts
from app.db.repositories import (
    claim_next_mvp_run_job,
    create_mvp_run_job,
    get_mvp_run_job,
    mark_mvp_run_failed,
    request_mvp_run_cancel,
    upsert_mvp_worker_status,
)
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _create_run(status: str = "queued") -> int:
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=131000,
            max_chunks=1,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        if status == "failed":
            mark_mvp_run_failed(db, run, "phase 131 failure")
            return run.id
        if status == "running":
            run.status = "running"
            run.started_at = datetime.utcnow() - timedelta(seconds=600)
            db.commit()
        return run.id


def _alert_ids(response):
    return [item.alert_id for item in response.alerts]


def test_stale_worker_alert():
    with SessionLocal() as db:
        worker = upsert_mvp_worker_status(db, worker_id="phase131-stale", status="running")
        worker.last_heartbeat_at = datetime.utcnow() - timedelta(seconds=500)
        db.commit()
        response = build_mvp_worker_alerts(db, stale_worker_seconds=120)

    assert "worker-stale-phase131-stale" in _alert_ids(response)
    assert response.critical_count >= 1


def test_failed_run_job_alert():
    run_id = _create_run(status="failed")
    with SessionLocal() as db:
        response = build_mvp_worker_alerts(db)

    alert = next(item for item in response.alerts if item.alert_id == f"run-failed-{run_id}")
    assert alert.severity == "critical"
    assert alert.run_id == run_id


def test_expired_queued_claim_and_recovery_available_alerts():
    run_id = _create_run()
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "phase131-claim", lease_seconds=120)
        assert run.id == run_id
        run.claim_expires_at = datetime.utcnow() - timedelta(seconds=60)
        db.commit()
        response = build_mvp_worker_alerts(db, stuck_job_seconds=300)

    ids = _alert_ids(response)
    assert "recovery-available" in ids
    assert f"stuck-queued-{run_id}" in ids


def test_stale_running_job_alert():
    run_id = _create_run()
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "phase131-running", lease_seconds=120)
        run.status = "running"
        run.heartbeat_at = datetime.utcnow() - timedelta(seconds=600)
        run.claim_expires_at = datetime.utcnow() - timedelta(seconds=60)
        db.commit()
        response = build_mvp_worker_alerts(db, stuck_job_seconds=300)

    alert = next(item for item in response.alerts if item.alert_id == f"stuck-running-{run_id}")
    assert alert.severity == "critical"
    assert alert.category == "run_job"


def test_cancel_pending_alert_and_endpoint_sorting():
    run_id = _create_run()
    with SessionLocal() as db:
        run = claim_next_mvp_run_job(db, "phase131-cancel", lease_seconds=120)
        run.status = "running"
        db.commit()
        request_mvp_run_cancel(db, run, requested_by="test", reason="pending")
        run = get_mvp_run_job(db, run_id)
        run.cancel_requested_at = datetime.utcnow() - timedelta(seconds=600)
        db.commit()

    response = client.get("/mvp/workers/alerts?stale_worker_seconds=120&stuck_job_seconds=300&limit=20")

    assert response.status_code == 200
    body = response.json()
    ids = [item["alert_id"] for item in body["alerts"]]
    severities = [item["severity"] for item in body["alerts"]]
    assert f"cancel-pending-{run_id}" in ids
    assert severities == sorted(severities, key={"critical": 0, "warning": 1, "info": 2}.get)
