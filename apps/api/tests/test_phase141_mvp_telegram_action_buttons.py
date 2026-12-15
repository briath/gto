from uuid import uuid4
from typing import Optional

from fastapi.testclient import TestClient

from app.core import mvp_notification_delivery
from app.core.telegram_alert_actions import (
    build_telegram_alert_callback,
    build_telegram_alert_reply_markup,
    parse_telegram_alert_callback,
)
from app.db.repositories import (
    create_mvp_alert_notification,
    get_mvp_worker_alert_state,
    get_or_create_mvp_notification_channel_config,
    list_mvp_worker_alert_events,
    update_mvp_notification_channel_config,
)
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _alert_id() -> str:
    return f"phase141-{uuid4().hex[:8]}"


def _known_alert(alert_id: Optional[str] = None) -> str:
    alert_id = alert_id or _alert_id()
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=alert_id,
            notification_type="critical_alert",
            severity="critical",
            recipient="telegram",
            channel="telegram",
            dedupe_key=f"phase141:{uuid4().hex}",
            message="phase 141 telegram action",
            metadata={"phase": 141},
        )
        assert row is not None
    return alert_id


def _callback_update(alert_id: str, action: str = "ack", *, username: str = "operator", minutes: int = 30) -> dict:
    return {
        "update_id": 141,
        "callback_query": {
            "id": f"callback-{uuid4().hex[:8]}",
            "from": {"id": 1001, "username": username},
            "message": {"chat": {"id": "test-chat"}},
            "data": build_telegram_alert_callback(action, alert_id, minutes=minutes),
        },
    }


def test_reply_markup_contains_alert_action_buttons():
    alert_id = _alert_id()
    markup = build_telegram_alert_reply_markup(alert_id)
    buttons = [button for row in markup["inline_keyboard"] for button in row]

    assert any(button["callback_data"] == f"mvp_alert:ack:{alert_id}" for button in buttons)
    assert any(button["callback_data"] == f"mvp_alert:assign:{alert_id}" for button in buttons)
    assert any(button["callback_data"] == f"mvp_alert:snooze:{alert_id}:30" for button in buttons)
    assert any(button["callback_data"] == f"mvp_alert:resolve:{alert_id}" for button in buttons)


def test_parse_callback_payload():
    parsed = parse_telegram_alert_callback("mvp_alert:snooze:alert-1:45")

    assert parsed.action == "snooze"
    assert parsed.alert_id == "alert-1"
    assert parsed.minutes == 45


def test_telegram_delivery_includes_inline_keyboard(monkeypatch):
    alert_id = _known_alert()
    captured = {}

    def fake_post(url: str, payload: dict, timeout: int) -> None:
        captured["payload"] = payload

    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
    monkeypatch.setattr(mvp_notification_delivery, "_post_telegram_message", fake_post)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", "telegram")
        update_mvp_notification_channel_config(db, config, enabled=True, dry_run=False)
        from app.core.mvp_notification_delivery import deliver_queued_mvp_notifications

        result = deliver_queued_mvp_notifications(db, limit=1, channel="telegram")

    assert result.sent_count == 1
    assert captured["payload"]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"mvp_alert:ack:{alert_id}"


def test_webhook_rejects_invalid_secret(monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "good-secret")
    response = client.post("/integrations/telegram/webhook", json=_callback_update(_alert_id()), headers={"X-Telegram-Bot-Api-Secret-Token": "bad-secret"})

    assert response.status_code == 403


def test_webhook_acknowledges_alert_with_valid_secret(monkeypatch):
    alert_id = _known_alert()
    answers = []
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "good-secret")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: answers.append((callback_id, text)))

    response = client.post(
        "/integrations/telegram/webhook",
        json=_callback_update(alert_id, "ack"),
        headers={"X-Telegram-Bot-Api-Secret-Token": "good-secret"},
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
        events = list_mvp_worker_alert_events(db, alert_id=alert_id, event_type="acknowledged")
    assert state.status == "acknowledged"
    assert state.acknowledged_by == "telegram:1001"
    assert events[0].actor == "telegram:1001"
    assert answers[0][1] == "Alert acknowledged."


def test_webhook_assigns_alert_to_telegram_actor(monkeypatch):
    alert_id = _known_alert()
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "assign", username="boss"))

    assert response.status_code == 200
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
        events = list_mvp_worker_alert_events(db, alert_id=alert_id, event_type="assigned")
    assert state.assigned_to == "telegram:1001"
    assert events[0].metadata_json


def test_webhook_snoozes_alert(monkeypatch):
    alert_id = _known_alert()
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "snooze", minutes=45))

    assert response.status_code == 200
    with SessionLocal() as db:
        state = get_mvp_worker_alert_state(db, alert_id)
    assert state.status == "snoozed"
    assert state.snoozed_until is not None


def test_webhook_unknown_action_returns_unhandled(monkeypatch):
    alert_id = _known_alert()
    answers = []
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: answers.append(text))
    update = _callback_update(alert_id, "ack")
    update["callback_query"]["data"] = f"mvp_alert:unknown:{alert_id}"

    response = client.post("/integrations/telegram/webhook", json=update)

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert answers == ["Unsupported alert action."]


def test_webhook_missing_alert_does_not_create_state(monkeypatch):
    alert_id = _alert_id()
    monkeypatch.setenv("TELEGRAM_ALLOW_ALL_ACTIONS", "true")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, "ack"))

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["status"] == "missing"
    with SessionLocal() as db:
        assert get_mvp_worker_alert_state(db, alert_id) is None
