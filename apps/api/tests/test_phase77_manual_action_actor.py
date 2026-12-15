import json

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _manual_event(actor):
    return client.post(
        "/knowledge-base/manual-action-events",
        json={
            "action": "build_run",
            "build_id": "kb_phase77_actor",
            "max_items": 3,
            "require_text": "RUN",
            "actor": actor,
            "checks": [{"label": "operator", "status": "ok"}],
        },
    )


def test_manual_action_actor_is_stored_in_metadata():
    response = _manual_event("admin")

    assert response.status_code == 200
    event = response.json()["event"]
    metadata = json.loads(event["metadata_json"])
    assert metadata["actor"] == "admin"


def test_manual_action_empty_actor_defaults_to_unknown_operator():
    response = _manual_event("   ")

    assert response.status_code == 200
    event = response.json()["event"]
    metadata = json.loads(event["metadata_json"])
    assert metadata["actor"] == "unknown_operator"


def test_manual_action_actor_is_trimmed():
    response = _manual_event("  senior_operator  ")

    assert response.status_code == 200
    event = response.json()["event"]
    metadata = json.loads(event["metadata_json"])
    assert metadata["actor"] == "senior_operator"


def test_manual_action_too_long_actor_returns_422():
    response = _manual_event("x" * 81)

    assert response.status_code == 422


def test_manual_action_default_message_contains_actor():
    response = _manual_event("operator77")

    assert response.status_code == 200
    assert "operator77" in response.json()["event"]["message"]
