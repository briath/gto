from datetime import datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_worker_alerts import build_mvp_worker_alerts
from app.db.repositories import get_mvp_worker_alert_state, upsert_mvp_worker_status
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _stale_worker_alert_id() -> str:
    worker_id = f"phase132-{uuid4().hex[:10]}"
    with SessionLocal() as db:
        worker = upsert_mvp_worker_status(db, worker_id=worker_id, status="running")
        worker.last_heartbeat_at = datetime.utcnow() - timedelta(seconds=600)
        db.commit()
    return f"worker-stale-{worker_id}"


def _alert_ids(response):
    return [item.alert_id for item in response.alerts]


def test_acknowledge_creates_alert_state_and_keeps_alert_visible():
    alert_id = _stale_worker_alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": "phase132", "note": "seen"})

    assert response.status_code == 200
    assert response.json()["status"] == "acknowledged"
    with SessionLocal() as db:
        alerts = build_mvp_worker_alerts(db, stale_worker_seconds=120, limit=100)
    alert = next(item for item in alerts.alerts if item.alert_id == alert_id)
    assert alert.state_status == "acknowledged"
    assert alert.is_acknowledged is True
    assert alert.note == "seen"


def test_repeated_acknowledge_updates_actor_and_note():
    alert_id = _stale_worker_alert_id()

    client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": "first", "note": "old"})
    response = client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": "second", "note": "new"})

    assert response.status_code == 200
    body = response.json()
    assert body["acknowledged_by"] == "second"
    assert body["note"] == "new"


def test_snooze_hides_alert_until_include_snoozed_true():
    alert_id = _stale_worker_alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/snooze", json={"actor": "phase132", "minutes": 15, "note": "later"})

    assert response.status_code == 200
    with SessionLocal() as db:
        hidden = build_mvp_worker_alerts(db, stale_worker_seconds=120, limit=100)
        shown = build_mvp_worker_alerts(db, stale_worker_seconds=120, limit=100, include_snoozed=True)
    assert alert_id not in _alert_ids(hidden)
    alert = next(item for item in shown.alerts if item.alert_id == alert_id)
    assert alert.is_snoozed is True
    assert alert.state_status == "snoozed"


def test_unsnooze_makes_alert_visible_again():
    alert_id = _stale_worker_alert_id()

    client.post(f"/mvp/workers/alerts/{alert_id}/snooze", json={"actor": "phase132", "minutes": 15})
    response = client.post(f"/mvp/workers/alerts/{alert_id}/unsnooze", json={"actor": "phase132", "note": "back"})

    assert response.status_code == 200
    with SessionLocal() as db:
        alerts = build_mvp_worker_alerts(db, stale_worker_seconds=120, limit=100)
    alert = next(item for item in alerts.alerts if item.alert_id == alert_id)
    assert alert.state_status == "open"
    assert alert.is_snoozed is False


def test_resolve_hides_alert_but_dynamic_builder_still_runs():
    alert_id = _stale_worker_alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/resolve", json={"actor": "phase132", "note": "handled"})

    assert response.status_code == 200
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
        alerts = build_mvp_worker_alerts(db, stale_worker_seconds=120, limit=100)
    assert state is not None
    assert state.status == "resolved"
    assert alert_id not in _alert_ids(alerts)
