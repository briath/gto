from datetime import datetime, timedelta
from typing import Tuple
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_alert_notifications import _notification_candidates, build_mvp_alert_notifications
from app.db.repositories import create_mvp_run_job, get_mvp_alert_notification_by_dedupe_key, mark_mvp_run_failed, upsert_mvp_worker_status
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import MvpWorkerAlert


client = TestClient(app)


def _failed_run_alert_id() -> Tuple[str, int]:
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=135000,
            max_chunks=1,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        mark_mvp_run_failed(db, run, "phase 135 failure")
        return f"run-failed-{run.id}", run.id


def _stale_worker_alert_id() -> str:
    worker_id = f"phase135-{uuid4().hex[:10]}"
    with SessionLocal() as db:
        worker = upsert_mvp_worker_status(db, worker_id=worker_id, status="running")
        worker.last_heartbeat_at = datetime.utcnow() - timedelta(seconds=600)
        db.commit()
    return f"worker-stale-{worker_id}"


def test_critical_alert_creates_notification_and_dedupes():
    alert_id = _stale_worker_alert_id()

    with SessionLocal() as db:
        first, first_skipped = build_mvp_alert_notifications(db, recipient="dashboard", channel="dashboard", limit=100)
        second, second_skipped = build_mvp_alert_notifications(db, recipient="dashboard", channel="dashboard", limit=100)

    assert any(item.alert_id == alert_id and item.notification_type == "critical_alert" for item in first)
    assert first_skipped >= 0
    assert all(item.alert_id != alert_id or item.notification_type != "critical_alert" for item in second)
    assert second_skipped >= 1


def test_warning_alert_without_assignment_has_no_notification_candidate():
    alert = MvpWorkerAlert(
        alert_id="phase135-warning",
        severity="warning",
        category="queue",
        title="Queued run job has expired claim",
        message="warning only",
        created_at=datetime.utcnow(),
    )

    assert _notification_candidates(alert, "dashboard") == []


def test_assigned_alert_creates_notification():
    alert_id = _stale_worker_alert_id()
    client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase135", "assigned_to": "dashboard"})

    response = client.post("/mvp/workers/notifications/build", json={"recipient": "dashboard", "channel": "dashboard", "limit": 100})

    assert response.status_code == 200
    assert any(item["alert_id"] == alert_id and item["notification_type"] == "assigned" for item in response.json()["notifications"])


def test_notification_list_and_mark_status_endpoints():
    alert_id = _stale_worker_alert_id()
    client.post("/mvp/workers/notifications/build", json={"recipient": "dashboard", "channel": "dashboard", "limit": 100})
    listed = client.get("/mvp/workers/notifications?limit=100")
    notification = next(item for item in listed.json()["notifications"] if item["alert_id"] == alert_id)

    sent = client.post(f"/mvp/workers/notifications/{notification['id']}/mark-sent")
    skipped = client.post(f"/mvp/workers/notifications/{notification['id']}/mark-skipped")

    assert listed.status_code == 200
    assert sent.json()["status"] == "sent"
    assert skipped.json()["status"] == "skipped"


def test_failed_run_job_notification_contains_run_id_metadata():
    alert_id, run_id = _failed_run_alert_id()

    client.post("/mvp/workers/notifications/build", json={"recipient": "dashboard", "channel": "dashboard", "limit": 100})

    with SessionLocal() as db:
        notification = get_mvp_alert_notification_by_dedupe_key(db, f"{alert_id}:failed_run_job:dashboard")

    assert notification is not None
    response = client.get("/mvp/workers/notifications?limit=100")
    item = next(item for item in response.json()["notifications"] if item["dedupe_key"] == f"{alert_id}:failed_run_job:dashboard")
    assert item["metadata"]["run_id"] == run_id
