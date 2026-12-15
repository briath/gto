from uuid import uuid4

from fastapi.testclient import TestClient

from app.core import mvp_notification_delivery, telegram_alert_actions
from app.core.telegram_alert_actions import TelegramAlertActionResult, build_telegram_alert_callback, update_telegram_message_ref
from app.db.repositories import (
    create_mvp_alert_notification,
    create_or_update_mvp_telegram_message_ref,
    get_mvp_telegram_message_ref,
    get_or_create_mvp_notification_channel_config,
    list_mvp_telegram_message_refs,
    mark_mvp_telegram_message_ref_updated,
    mark_mvp_telegram_message_ref_update_failed,
    update_mvp_notification_channel_config,
)
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _alert_id() -> str:
    return f"phase144-{uuid4().hex[:8]}"


def _notification(alert_id: str = None) -> int:
    alert_id = alert_id or _alert_id()
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=alert_id,
            notification_type="critical_alert",
            severity="critical",
            recipient="telegram",
            channel="telegram",
            dedupe_key=f"phase144:{uuid4().hex}",
            message="phase 144 refs",
            metadata={"phase": 144},
        )
        assert row is not None
        return row.id


def _callback_update(alert_id: str) -> dict:
    return {
        "update_id": 144,
        "callback_query": {
            "id": f"callback-{uuid4().hex[:8]}",
            "from": {"id": 1441, "username": "phase144"},
            "message": {"chat": {"id": "callback-chat"}, "message_id": 144},
            "data": build_telegram_alert_callback("ack", alert_id),
        },
    }


def _result(alert_id: str) -> TelegramAlertActionResult:
    return TelegramAlertActionResult(
        ok=True,
        action="ack",
        alert_id=alert_id,
        actor="telegram:1441",
        role="allowed",
        status="acknowledged",
        message="Alert acknowledged.",
    )


def test_repository_upsert_creates_and_updates_ref():
    alert_id = _alert_id()

    with SessionLocal() as db:
        first = create_or_update_mvp_telegram_message_ref(
            db,
            alert_id=alert_id,
            notification_id=1,
            chat_id="chat-a",
            message_id="10",
            status="sent",
            metadata={"first": True},
        )
        second = create_or_update_mvp_telegram_message_ref(
            db,
            alert_id=alert_id,
            notification_id=1,
            chat_id="chat-a",
            message_id="10",
            status="callback_seen",
            metadata={"second": True},
        )

    assert first.id == second.id
    assert second.status == "callback_seen"
    assert '"second": true' in second.metadata_json


def test_delivery_saves_ref_from_send_message_response(monkeypatch):
    alert_id = _alert_id()
    notification_id = _notification(alert_id)

    def fake_post(url: str, payload: dict, timeout: int) -> dict:
        return {"ok": True, "result": {"message_id": 501, "chat": {"id": "delivery-chat"}}}

    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "delivery-chat")
    monkeypatch.setattr(mvp_notification_delivery, "_post_telegram_message", fake_post)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", "telegram")
        update_mvp_notification_channel_config(db, config, enabled=True, dry_run=False)
        from app.core.mvp_notification_delivery import deliver_mvp_notification

        result = deliver_mvp_notification(db, notification_id)
        refs = list_mvp_telegram_message_refs(db, alert_id=alert_id)

    assert result.status_after == "sent"
    assert len(refs) == 1
    assert refs[0].chat_id == "delivery-chat"
    assert refs[0].message_id == "501"
    assert refs[0].notification_id == notification_id


def test_callback_saves_ref_from_message(monkeypatch):
    alert_id = _alert_id()
    _notification(alert_id)
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "1441")
    monkeypatch.delenv("TELEGRAM_ALLOW_ALL_ACTIONS", raising=False)
    monkeypatch.setattr("app.main.answer_telegram_callback_query", lambda callback_id, text: None)
    monkeypatch.setattr("app.main.edit_telegram_callback_message", lambda callback_query, result: telegram_alert_actions.TelegramMessageUpdateResult(False, "telegram_disabled"))

    response = client.post("/integrations/telegram/webhook", json=_callback_update(alert_id))

    assert response.status_code == 200
    with SessionLocal() as db:
        refs = list_mvp_telegram_message_refs(db, alert_id=alert_id)
    assert len(refs) == 1
    assert refs[0].chat_id == "callback-chat"
    assert refs[0].message_id == "144"
    assert refs[0].status == "callback_seen"


def test_list_endpoint_filters_by_alert_id():
    first_alert = _alert_id()
    second_alert = _alert_id()
    with SessionLocal() as db:
        create_or_update_mvp_telegram_message_ref(db, alert_id=first_alert, chat_id="chat-1", message_id="1")
        create_or_update_mvp_telegram_message_ref(db, alert_id=second_alert, chat_id="chat-2", message_id="2")

    response = client.get(f"/integrations/telegram/message-refs?alert_id={first_alert}")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert body["refs"][0]["alert_id"] == first_alert


def test_mark_ref_update_success_and_failure():
    alert_id = _alert_id()
    with SessionLocal() as db:
        ref = create_or_update_mvp_telegram_message_ref(db, alert_id=alert_id, chat_id="chat", message_id="1")
        failed = mark_mvp_telegram_message_ref_update_failed(db, ref, "boom")
        assert failed.status == "update_failed"
        assert failed.last_update_error == "boom"
        updated = mark_mvp_telegram_message_ref_updated(db, failed)

    assert updated.status == "updated"
    assert updated.last_update_at is not None
    assert updated.last_update_error is None


def test_update_by_reference_marks_success(monkeypatch):
    alert_id = _alert_id()
    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setattr(telegram_alert_actions, "_post_telegram_api", lambda url, payload, timeout: {"ok": True})

    with SessionLocal() as db:
        ref = create_or_update_mvp_telegram_message_ref(db, alert_id=alert_id, chat_id="chat", message_id="1")
        result = update_telegram_message_ref(db, ref, _result(alert_id))
        stored = get_mvp_telegram_message_ref(db, ref.id)

    assert result.updated is True
    assert stored.status == "updated"
    assert stored.last_update_at is not None


def test_update_by_reference_marks_failure(monkeypatch):
    alert_id = _alert_id()
    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")

    def fake_post(url: str, payload: dict, timeout: int):
        raise RuntimeError("telegram_http_400")

    monkeypatch.setattr(telegram_alert_actions, "_post_telegram_api", fake_post)

    with SessionLocal() as db:
        ref = create_or_update_mvp_telegram_message_ref(db, alert_id=alert_id, chat_id="chat", message_id="1")
        result = update_telegram_message_ref(db, ref, _result(alert_id))
        stored = get_mvp_telegram_message_ref(db, ref.id)

    assert result.updated is False
    assert result.error == "telegram_http_400"
    assert stored.status == "update_failed"
    assert stored.last_update_error == "telegram_http_400"
