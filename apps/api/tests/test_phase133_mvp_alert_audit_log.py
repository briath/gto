from uuid import uuid4

from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _alert_id(prefix: str = "phase133") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def test_acknowledge_creates_audit_event():
    alert_id = _alert_id()

    state_response = client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": "phase133-ack", "note": "seen"})
    events_response = client.get(f"/mvp/workers/alerts/{alert_id}/events")

    assert state_response.status_code == 200
    assert events_response.status_code == 200
    event = events_response.json()["events"][0]
    assert event["event_type"] == "acknowledged"
    assert event["actor"] == "phase133-ack"
    assert event["previous_status"] == "open"
    assert event["next_status"] == "acknowledged"
    assert event["note"] == "seen"


def test_snooze_event_records_snoozed_until_and_metadata():
    alert_id = _alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/snooze", json={"actor": "phase133-snooze", "minutes": 30, "note": "later"})

    assert response.status_code == 200
    events = client.get(f"/mvp/workers/alerts/{alert_id}/events").json()["events"]
    event = events[0]
    assert event["event_type"] == "snoozed"
    assert event["snoozed_until"] is not None
    assert event["metadata"]["minutes"] == 30


def test_unsnooze_event_records_previous_and_next_status():
    alert_id = _alert_id()

    client.post(f"/mvp/workers/alerts/{alert_id}/snooze", json={"actor": "phase133-unsnooze", "minutes": 15})
    response = client.post(f"/mvp/workers/alerts/{alert_id}/unsnooze", json={"actor": "phase133-unsnooze", "note": "back"})

    assert response.status_code == 200
    event = client.get(f"/mvp/workers/alerts/{alert_id}/events").json()["events"][0]
    assert event["event_type"] == "unsnoozed"
    assert event["previous_status"] == "snoozed"
    assert event["next_status"] == "open"


def test_resolve_event_records_note():
    alert_id = _alert_id()

    response = client.post(f"/mvp/workers/alerts/{alert_id}/resolve", json={"actor": "phase133-resolve", "note": "handled"})

    assert response.status_code == 200
    event = client.get(f"/mvp/workers/alerts/{alert_id}/events").json()["events"][0]
    assert event["event_type"] == "resolved"
    assert event["note"] == "handled"


def test_global_alert_events_filter_by_event_type_and_actor():
    alert_id = _alert_id()
    actor = f"actor-{uuid4().hex[:8]}"

    client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": actor, "note": "filter"})
    client.post(f"/mvp/workers/alerts/{alert_id}/resolve", json={"actor": actor, "note": "done"})

    by_type = client.get("/mvp/workers/alert-events?event_type=resolved&limit=50")
    by_actor = client.get(f"/mvp/workers/alert-events?actor={actor}&limit=50")

    assert by_type.status_code == 200
    assert any(event["alert_id"] == alert_id and event["event_type"] == "resolved" for event in by_type.json()["events"])
    assert by_actor.status_code == 200
    actor_events = [event for event in by_actor.json()["events"] if event["alert_id"] == alert_id]
    assert {event["event_type"] for event in actor_events} == {"acknowledged", "resolved"}


def test_repository_events_are_committed_with_state():
    alert_id = _alert_id()
    client.post(f"/mvp/workers/alerts/{alert_id}/acknowledge", json={"actor": "phase133-db"})

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_worker_alert_state, list_mvp_worker_alert_events

        state = get_mvp_worker_alert_state(db, alert_id)
        events = list_mvp_worker_alert_events(db, alert_id=alert_id)

    assert state is not None
    assert state.status == "acknowledged"
    assert len(events) == 1
    assert events[0].event_type == "acknowledged"
