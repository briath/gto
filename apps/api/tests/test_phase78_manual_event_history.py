from fastapi.testclient import TestClient

from app.db.repositories import create_knowledge_base_event
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _manual(action: str, actor: str, suffix: str, from_approval: str = "kba_phase78"):
    payload = {
        "action": action,
        "actor": actor,
        "from_approval": from_approval,
        "require_text": "PROMOTE" if action == "candidate_promote" else "RUN",
        "checks": [{"label": "operator", "status": "ok"}],
    }
    if action == "build_run":
        payload["build_id"] = f"kb_phase78_{suffix}"
    else:
        payload["candidate_id"] = f"kbc_phase78_{suffix}"
    response = client.post("/knowledge-base/manual-action-events", json=payload)
    assert response.status_code == 200
    return response.json()["event"]


def _history(**params):
    return client.get("/knowledge-base/manual-action-events", params=params)


def test_manual_event_history_returns_manual_events_only():
    _manual("candidate_promote", "actor_only", "manual_only")
    with SessionLocal() as db:
        create_knowledge_base_event(db, event_type="primary_audit", status="ok", message="not manual")

    response = _history(actor="actor_only")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert all("manual" in event["event_type"] for event in body["events"])


def test_manual_event_history_filters_by_actor():
    _manual("build_run", "actor_a", "actor_a")
    _manual("build_run", "actor_b", "actor_b")

    response = _history(actor="actor_a")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert all('"actor":"actor_a"' in event["metadata_json"] for event in body["events"])
    assert "actor_a" in body["actor_counts"]


def test_manual_event_history_filters_by_action():
    _manual("candidate_promote", "actor_action", "promote")
    _manual("build_run", "actor_action", "run")

    response = _history(actor="actor_action", action="candidate_promote")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert all('"action":"candidate_promote"' in event["metadata_json"] for event in body["events"])
    assert body["action_counts"]["candidate_promote"] == body["total_count"]


def test_manual_event_history_filters_by_from_approval():
    _manual("candidate_build_run", "actor_approval", "approval_a", from_approval="kba_phase78_a")
    _manual("candidate_build_run", "actor_approval", "approval_b", from_approval="kba_phase78_b")

    response = _history(from_approval="kba_phase78_a")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert all('"from_approval":"kba_phase78_a"' in event["metadata_json"] for event in body["events"])


def test_manual_event_history_respects_limit():
    _manual("build_run", "actor_limit", "limit_a")
    _manual("build_run", "actor_limit", "limit_b")
    _manual("build_run", "actor_limit", "limit_c")

    response = _history(actor="actor_limit", limit=2)

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 2
    assert len(body["events"]) == 2
