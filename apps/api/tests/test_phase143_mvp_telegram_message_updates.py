from datetime import datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core import telegram_alert_actions
from app.core.telegram_alert_actions import (
    TelegramAlertActionResult,
    build_telegram_action_state_reply_markup,
    build_telegram_alert_callback,
    edit_telegram_callback_message,
    format_telegram_alert_action_state_message,
)
from app.db.repositories import create_mvp_alert_notification
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _alert_id() -> str:
    return f"phase143-{uuid4().hex[:8]}"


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
            dedupe_key=f"phase143:{uuid4().hex}",
            message="phase 143 message update",
            metadata={"phase": 143},
        )
        assert row is not None
    return alert_id


def _callback_update(alert_id: str, action: str = "ack", *, user_id: int = 1431, include_message_id: bool = True) -> dict:
    message = {"chat": {"id": "test-chat"}}
    if include_message_id:
        message["message_id"] = 77
    return {
        "update_id": 143,
        "callback_query": {
            "id": f"callback-{uuid4().hex[:8]}",
            "from": {"id": user_id, "username": "phase143"},
            "message": message,
            "data": build_telegram_alert_callback(action, alert_id),
        },
    }


def _result(action: str = "ack") -> TelegramAlertActionResult:
    return TelegramAlertActionResult(
        ok=True,
        action=action,
        alert_id="alert-143",
        actor="telegram:1431",
        role="allowed",
        status="acknowledged",
        message="Alert acknowledged.",
    )


def test_action_state_message_formatter_escapes_html():
    result = TelegramAlertActionResult(
        ok=True,
        action="ack",
        alert_id="<alert>",
        actor="telegram:1431",
        role="allowed",
        status="acknowledged",
        message="<done>",
    )

    text = format_telegram_alert_action_state_message(result, now=datetime(2026, 5, 26, 12, 0, 0))

    assert "&lt;alert&gt;" in text
    assert "&lt;done&gt;" in text
    assert "2026-05-26T12:00:00Z" in text


def test_resolve_state_markup_keeps_only_dashboard(monkeypatch):
    monkeypatch.setenv("MVP_DASHBOARD_URL", "https://example.test/kb/mvp-dashboard")

    markup = build_telegram_action_state_reply_markup()

    assert markup == {"inline_keyboard": [[{"text": "Dashboard", "url": "https://example.test/kb/mvp-dashboard"}]]}


def test_edit_callback_message_posts_edit_payload(monkeypatch):
    captured = {}

    def fake_post(url: str, payload: dict, timeout: int) -> None:
        captured["url"] = url
        captured["payload"] = payload
        captured["timeout"] = timeout

    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_TIMEOUT_SECONDS", "6")
    monkeypatch.setattr(telegram_alert_actions, "_post_telegram_api", fake_post)

    update_result = edit_telegram_callback_message(_callback_update("alert-143")["callback_query"], _result())

    assert update_result.updated is True
    assert captured["url"] == "https://api.telegram.org/bottoken/editMessageText"
    assert captured["payload"]["chat_id"] == "test-chat"
    assert captured["payload"]["message_id"] == 77
    assert "Alert acknowledged." in captured["payload"]["text"]
    assert captured["timeout"] == 6


def test_missing_message_reference_does_not_fail(monkeypatch):
    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")

    update_result = edit_telegram_callback_message(_callback_update("alert-143", include_message_id=False)["callback_query"], _result())

    assert update_result.updated is False
    assert update_result.error == "missing_message_reference"


def test_successful_webhook_updates_message(monkeypatch):
    alert_id = _known_alert()
    updates = []
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1431")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)
    monkeypatch.setattr("app.main.edit_telegram_callback_message", lambda callback_query, result: updates.append((callback_query, result)) or telegram_alert_actions.TelegramMessageUpdateResult(True))

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id))

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["message_updated"] is True
    assert body["message_update_error"] is None
    assert updates[0][1].action == "ack"


def test_forbidden_webhook_does_not_update_message(monkeypatch):
    alert_id = _known_alert()
    updates = []
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USER_IDS", raising=False)
    monkeypatch.delenv("TELEGRAM_ADMIN_USER_IDS", raising=False)
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)
    monkeypatch.setattr("app.main.edit_telegram_callback_message", lambda callback_query, result: updates.append((callback_query, result)) or telegram_alert_actions.TelegramMessageUpdateResult(True))

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id, user_id=9000))

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert body["status"] == "forbidden"
    assert body["message_updated"] is False
    assert updates == []


def test_edit_error_does_not_break_webhook(monkeypatch):
    alert_id = _known_alert()
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1431")
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)
    monkeypatch.setattr("app.main.edit_telegram_callback_message", lambda callback_query, result: telegram_alert_actions.TelegramMessageUpdateResult(False, "telegram_http_400"))

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id))

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["message_updated"] is False
    assert body["message_update_error"] == "telegram_http_400"
