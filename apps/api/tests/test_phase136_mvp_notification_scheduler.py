from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_notification_scheduler import run_notification_scheduler_once
from app.db.repositories import get_or_create_mvp_notification_scheduler_state
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def test_run_once_creates_and_updates_scheduler_state():
    scheduler_id = f"phase136-{uuid4().hex[:10]}"

    with SessionLocal() as db:
        state, notifications, skipped_count = run_notification_scheduler_once(db, scheduler_id=scheduler_id, recipient="dashboard", channel="dashboard", limit=10)

    assert state.scheduler_id == scheduler_id
    assert state.status == "idle"
    assert state.last_started_at is not None
    assert state.last_finished_at is not None
    assert state.last_created_count == len(notifications)
    assert state.last_skipped_count == skipped_count


def test_run_once_failed_path_saves_failed_status():
    scheduler_id = f"phase136-fail-{uuid4().hex[:8]}"

    def broken_builder(*args, **kwargs):
        raise RuntimeError("phase136 boom")

    with SessionLocal() as db:
        try:
            run_notification_scheduler_once(db, scheduler_id=scheduler_id, builder=broken_builder)
        except RuntimeError:
            pass
        state = get_or_create_mvp_notification_scheduler_state(db, scheduler_id)

    assert state.status == "failed"
    assert "phase136 boom" in (state.last_error or "")


def test_scheduler_status_endpoint_and_run_once_endpoint():
    scheduler_id = f"phase136-api-{uuid4().hex[:8]}"

    run_response = client.post(
        "/mvp/workers/notifications/scheduler/run-once",
        json={"scheduler_id": scheduler_id, "recipient": "dashboard", "channel": "dashboard", "limit": 10, "interval_seconds": 5},
    )
    status_response = client.get(f"/mvp/workers/notifications/scheduler?scheduler_id={scheduler_id}")

    assert run_response.status_code == 200
    assert run_response.json()["state"]["status"] == "idle"
    assert status_response.status_code == 200
    assert status_response.json()["scheduler_id"] == scheduler_id
    assert status_response.json()["interval_seconds"] == 5


def test_stop_endpoint_sets_stopped():
    scheduler_id = f"phase136-stop-{uuid4().hex[:8]}"

    response = client.post(f"/mvp/workers/notifications/scheduler/stop?scheduler_id={scheduler_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "stopped"
