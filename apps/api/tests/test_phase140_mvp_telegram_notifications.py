from uuid import uuid4

from app.core import mvp_notification_delivery
from app.core.mvp_notification_delivery import (
    deliver_mvp_notification,
    deliver_queued_mvp_notifications,
    format_telegram_notification_message,
)
from app.db.repositories import (
    create_mvp_alert_notification,
    get_mvp_alert_notification,
    get_or_create_mvp_notification_channel_config,
    update_mvp_notification_channel_config,
)
from app.db.session import SessionLocal


def _recipient() -> str:
    return f"phase140-{uuid4().hex[:8]}"


def _notification(recipient: str = "telegram", *, message: str = "phase 140 telegram") -> int:
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=f"phase140-{uuid4().hex[:8]}",
            notification_type="critical_alert",
            severity="critical",
            recipient=recipient,
            channel="telegram",
            dedupe_key=f"phase140:{uuid4().hex}",
            message=message,
            metadata={"phase": 140, "assigned_to": "operator"},
        )
        assert row is not None
        return row.id


def test_telegram_default_config_is_safe():
    recipient = _recipient()

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", recipient)

    assert config.enabled is False
    assert config.dry_run is True
    assert config.min_severity == "critical"
    assert config.max_per_run == 5
    assert config.max_attempts == 3


def test_disabled_telegram_channel_skips_delivery():
    recipient = _recipient()
    notification_id = _notification(recipient)

    with SessionLocal() as db:
        result = deliver_queued_mvp_notifications(db, limit=20, channel="telegram")

    item = next(item for item in result.items if item.notification_id == notification_id)
    assert item.status_after == "skipped"
    assert item.error == "channel_disabled"


def test_telegram_dry_run_marks_sent_without_network():
    recipient = _recipient()
    notification_id = _notification(recipient)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", recipient)
        update_mvp_notification_channel_config(db, config, enabled=True, dry_run=True)
        result = deliver_queued_mvp_notifications(db, limit=20, channel="telegram")

    item = next(item for item in result.items if item.notification_id == notification_id)
    assert item.status_after == "sent"
    assert item.delivered is True
    assert item.error == "dry_run"


def test_telegram_missing_token_or_chat_fails(monkeypatch):
    recipient = _recipient()
    notification_id = _notification(recipient)
    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", recipient)
        update_mvp_notification_channel_config(db, config, enabled=True, dry_run=False)
        item = deliver_mvp_notification(db, notification_id)

    assert item.status_after == "failed"
    assert item.error == "telegram_missing_token_or_chat_id"


def test_telegram_message_escapes_html():
    notification_id = _notification(message="<b>bad</b>")

    with SessionLocal() as db:
        notification = get_mvp_alert_notification(db, notification_id)
        text = format_telegram_notification_message(notification)

    assert "&lt;b&gt;bad&lt;/b&gt;" in text
    assert "Owner: operator" in text


def test_telegram_delivery_posts_to_bot_api(monkeypatch):
    recipient = _recipient()
    notification_id = _notification(recipient)
    captured = {}

    def fake_post(url: str, payload: dict, timeout: int) -> None:
        captured["url"] = url
        captured["payload"] = payload
        captured["timeout"] = timeout

    monkeypatch.setenv("TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
    monkeypatch.setenv("TELEGRAM_TIMEOUT_SECONDS", "7")
    monkeypatch.setattr(mvp_notification_delivery, "_post_telegram_message", fake_post)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "telegram", recipient)
        update_mvp_notification_channel_config(db, config, enabled=True, dry_run=False)
        item = deliver_mvp_notification(db, notification_id)

    assert item.status_after == "sent"
    assert captured["url"] == "https://api.telegram.org/bottest-token/sendMessage"
    assert captured["payload"]["chat_id"] == "test-chat"
    assert "[MVP Alert]" in captured["payload"]["text"]
    assert captured["timeout"] == 7
