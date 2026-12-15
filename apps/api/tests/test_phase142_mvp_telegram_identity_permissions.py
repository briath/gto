from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.telegram_alert_actions import (
    authorize_telegram_alert_action,
    build_telegram_alert_callback,
    parse_telegram_user_ids,
)
from app.db.repositories import create_mvp_alert_notification, get_mvp_worker_alert_state, list_mvp_worker_alert_events
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _alert_id() -> str:
    return f"phase142-{uuid4().hex[:8]}"


def _known_alert() -> str:
    alert_id = _alert_id()
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=alert_id,
            notification_type="critical_alert",
            severity="critical",
            recipient="telegram",
            channel="telegram",
            dedupe_key=f"phase142:{uuid4().hex}",
            message="phase 142 policy",
            metadata={"phase": 142},
        )
        assert row is not None
    return alert_id


def _callback_update(alert_id: str, action: str = "ack", *, user_id: int = 1421, username: str = "phase142") -> dict:
    return {
        "update_id": 142,
        "callback_query": {
            "id": f"callback-{uuid4().hex[:8]}",
            "from": {"id": user_id, "username": username},
            "message": {"chat": {"id": "test-chat"}},
            "data": build_telegram_alert_callback(action, alert_id),
        },
    }


def test_parse_telegram_user_ids_cleans_spaces_and_duplicates():
    assert parse_telegram_user_ids(" 1,2, 2,,3 ") == {"1", "2", "3"}


def test_empty_policy_denies_by_default(monkeypatch):
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USER_IDS", raising=False)
    monkeypatch.delenv("TELEGRAM_ADMIN_USER_IDS", raising=False)

    auth = authorize_telegram_alert_action("1001", "ack")

    assert auth.allowed is False
    assert auth.reason == "policy_not_configured"
    assert auth.role == "unknown"


def test_allow_all_policy_allows_local_development(monkeypatch):
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")

    auth = authorize_telegram_alert_action("1001", "resolve")

    assert auth.allowed is True
    assert auth.role == "allow_all"


def test_allowed_user_can_ack_but_cannot_resolve(monkeypatch):
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1001")
    monkeypatch.delenv("TELEGRAM_ADMIN_USER_IDS", raising=False)

    ack = authorize_telegram_alert_action("1001", "ack")
    resolve = authorize_telegram_alert_action("1001", "resolve")

    assert ack.allowed is True
    assert ack.role == "allowed"
    assert resolve.allowed is False
    assert resolve.reason == "resolve_requires_admin"


def test_admin_user_can_resolve(monkeypatch):
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ADMIN_USER_IDS", "1001")

    auth = authorize_telegram_alert_action("1001", "resolve")

    assert auth.allowed is True
    assert auth.role == "admin"


def test_unknown_user_is_denied(monkeypatch):
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1001")
    monkeypatch.setenv("TELEGRAM_ADMIN_USER_IDS", "2002")

    auth = authorize_telegram_alert_action("3003", "ack")

    assert auth.allowed is False
    assert auth.reason == "user_not_allowed"


def test_forbidden_callback_does_not_change_alert_state(monkeypatch):
    alert_id = _known_alert()
    answers = []
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USER_IDS", raising=False)
    monkeypatch.delenv("TELEGRAM_ADMIN_USER_IDS", raising=False)
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: answers.append(text))

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "ack", user_id=3003))

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["status"] == "forbidden"
    assert response.json()["role"] == "unknown"
    with SessionLocal() as db:
        assert get_mvp_worker_alert_state(db, alert_id) is None
    assert answers == ["Action forbidden: policy_not_configured."]


def test_allowed_callback_records_stable_telegram_id_actor(monkeypatch):
    alert_id = _known_alert()
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1421")
    monkeypatch.delenv("TELEGRAM_ADMIN_USER_IDS", raising=False)
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "ack", user_id=1421, username="renamed_later"))

    assert response.status_code == 200
    assert response.json()["ok"] is True
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
        events = list_mvp_worker_alert_events(db, alert_id=alert_id, event_type="acknowledged")
    assert state.acknowledged_by == "telegram:1421"
    assert events[0].actor == "telegram:1421"
    assert events[0].note == "Telegram inline action by @renamed_later"


def test_admin_callback_can_resolve(monkeypatch):
    alert_id = _known_alert()
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USER_IDS", raising=False)
    monkeypatch.setenv("TELEGRAM_ADMIN_USER_IDS", "1421")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "resolve", user_id=1421))

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["role"] == "admin"
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
    assert state.status == "resolved"
