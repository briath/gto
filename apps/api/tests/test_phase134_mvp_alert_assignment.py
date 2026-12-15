from datetime import datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_worker_alerts import build_mvp_worker_alerts
from app.db.repositories import get_mvp_worker_alert_state, list_mvp_worker_alert_events, upsert_mvp_worker_status
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _stale_worker_alert_id() -> str:
    worker_id = f"phase134-{uuid4().hex[:10]}"
    with SessionLocal() as db:
        worker = upsert_mvp_worker_status(db, worker_id=worker_id, status="running")
        worker.last_heartbeat_at = datetime.utcnow() - timedelta(seconds=600)
        db.commit()
    return f"worker-stale-{worker_id}"


def test_assign_creates_state_and_audit_event():
    alert_id = _stale_worker_alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-a", "note": "mine"})

    assert response.status_code == 200
    body = response.json()
    assert body["assigned_to"] == "operator-a"
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
        events = list_mvp_worker_alert_events(db, alert_id=alert_id, event_type="assigned")
    assert state is not None
    assert state.assigned_to == "operator-a"
    assert events
    assert events[0].event_type == "assigned"


def test_reassignment_records_previous_and_next_assignee():
    alert_id = _stale_worker_alert_id()

    client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-a"})
    response = client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-b"})

    assert response.status_code == 200
    event = client.get(f"/mvp/workers/alerts/{alert_id}/events?limit=5").json()["events"][0]
    assert event["event_type"] == "assigned"
    assert event["metadata"]["previous_assignee"] == "operator-a"
    assert event["metadata"]["next_assignee"] == "operator-b"


def test_unassign_clears_owner_and_writes_event():
    alert_id = _stale_worker_alert_id()

    client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-a"})
    response = client.post(f"/mvp/workers/alerts/{alert_id}/unassign", json={"actor": "phase134", "note": "free"})

    assert response.status_code == 200
    assert response.json()["assigned_to"] is None
    event = client.get(f"/mvp/workers/alerts/{alert_id}/events?limit=5").json()["events"][0]
    assert event["event_type"] == "unassigned"
    assert event["metadata"]["previous_assignee"] == "operator-a"


def test_alert_builder_returns_assignment_and_filters_owner():
    alert_id = _stale_worker_alert_id()
    client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-a"})

    with SessionLocal() as db:
        assigned = build_mvp_worker_alerts(db, assigned_to="operator-a", stale_worker_seconds=120, limit=100)
        unassigned = build_mvp_worker_alerts(db, only_unassigned=True, stale_worker_seconds=120, limit=100)

    assert any(alert.alert_id == alert_id and alert.assigned_to == "operator-a" for alert in assigned.alerts)
    assert all(alert.alert_id != alert_id for alert in unassigned.alerts)


def test_alert_endpoint_owner_filters():
    alert_id = _stale_worker_alert_id()
    client.post(f"/mvp/workers/alerts/{alert_id}/assign", json={"actor": "phase134", "assigned_to": "operator-c"})

    assigned_response = client.get("/mvp/workers/alerts?assigned_to=operator-c&limit=100")
    unassigned_response = client.get("/mvp/workers/alerts?only_unassigned=true&limit=100")

    assert assigned_response.status_code == 200
    assert any(alert["alert_id"] == alert_id for alert in assigned_response.json()["alerts"])
    assert all(alert["alert_id"] != alert_id for alert in unassigned_response.json()["alerts"])
