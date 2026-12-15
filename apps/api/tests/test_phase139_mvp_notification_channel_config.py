from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_notification_delivery import deliver_queued_mvp_notifications
from app.db.repositories import (
    create_mvp_alert_notification,
    get_or_create_mvp_notification_channel_config,
    mark_mvp_alert_notification_failed,
    update_mvp_notification_channel_config,
)
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _recipient() -> str:
    return f"phase139-{uuid4().hex[:8]}"


def _notification(recipient: str, *, severity: str = "critical", channel: str = "dashboard") -> int:
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=f"phase139-{uuid4().hex[:8]}",
            notification_type="critical_alert",
            severity=severity,
            recipient=recipient,
            channel=channel,
            dedupe_key=f"phase139:{uuid4().hex}",
            message="phase 139 config",
            metadata={"phase": 139},
        )
        assert row is not None
        return row.id


def test_get_or_create_default_config():
    recipient = _recipient()

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "dashboard", recipient)

    assert config.enabled is True
    assert config.min_severity == "info"
    assert config.max_per_run == 20
    assert config.max_attempts == 3


def test_update_config_endpoint():
    recipient = _recipient()

    response = client.put(
        f"/mvp/workers/notifications/channel-configs/dashboard/{recipient}",
        json={"enabled": False, "min_severity": "critical", "max_per_run": 3, "max_attempts": 2, "dry_run": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is False
    assert body["min_severity"] == "critical"
    assert body["max_per_run"] == 3
    assert body["max_attempts"] == 2
    assert body["dry_run"] is True


def test_disabled_config_skips_delivery():
    recipient = _recipient()
    notification_id = _notification(recipient)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "dashboard", recipient)
        update_mvp_notification_channel_config(db, config, enabled=False)
        result = deliver_queued_mvp_notifications(db, limit=20, channel="dashboard")

    item = next(item for item in result.items if item.notification_id == notification_id)
    assert item.status_after == "skipped"
    assert item.error == "channel_disabled"


def test_min_severity_filters_warning():
    recipient = _recipient()
    notification_id = _notification(recipient, severity="warning")

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "dashboard", recipient)
        update_mvp_notification_channel_config(db, config, min_severity="critical")
        result = deliver_queued_mvp_notifications(db, limit=20, channel="dashboard")

    item = next(item for item in result.items if item.notification_id == notification_id)
    assert item.status_after == "skipped"
    assert "severity_below_min" in (item.error or "")


def test_max_per_run_limits_bulk_delivery_for_channel():
    recipient = _recipient()
    first = _notification(recipient)
    second = _notification(recipient)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "dashboard", recipient)
        update_mvp_notification_channel_config(db, config, max_per_run=1)
        result = deliver_queued_mvp_notifications(db, limit=20, channel="dashboard")

    delivered = {item.notification_id for item in result.items}
    assert result.processed_count == 1
    assert len(delivered.intersection({first, second})) == 1


def test_dry_run_marks_sent_with_dry_run_result():
    recipient = _recipient()
    notification_id = _notification(recipient)

    with SessionLocal() as db:
        config = get_or_create_mvp_notification_channel_config(db, "dashboard", recipient)
        update_mvp_notification_channel_config(db, config, dry_run=True)
        result = deliver_queued_mvp_notifications(db, limit=20, channel="dashboard")

    item = next(item for item in result.items if item.notification_id == notification_id)
    assert item.status_after == "sent"
    assert item.error == "dry_run"


def test_failure_uses_config_max_attempts():
    recipient = _recipient()
    notification_id = _notification(recipient, channel="unsupported")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        config = get_or_create_mvp_notification_channel_config(db, "unsupported", recipient)
        update_mvp_notification_channel_config(db, config, max_attempts=1)
        notification = get_mvp_alert_notification(db, notification_id)
        failed = mark_mvp_alert_notification_failed(db, notification, "boom")

    assert failed.max_attempts == 1
    assert failed.dead_letter_at is not None
