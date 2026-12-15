from datetime import datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_notification_retry import retry_failed_mvp_notifications
from app.db.repositories import (
    create_mvp_alert_notification,
    list_retryable_mvp_alert_notifications,
    mark_mvp_alert_notification_failed,
    mark_mvp_alert_notification_sent,
)
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _notification(channel: str = "dashboard"):
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=f"phase138-{uuid4().hex[:8]}",
            notification_type="critical_alert",
            severity="critical",
            recipient="dashboard",
            channel=channel,
            dedupe_key=f"phase138:{uuid4().hex}",
            message="phase 138 retry",
            metadata={"phase": 138},
        )
        assert row is not None
        return row.id


def test_failed_notification_gets_attempt_and_next_retry():
    notification_id = _notification("unsupported")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        notification = get_mvp_alert_notification(db, notification_id)
        failed = mark_mvp_alert_notification_failed(db, notification, "temporary")

    assert failed.attempt_count == 1
    assert failed.next_retry_at is not None
    assert failed.dead_letter_at is None


def test_exhausted_attempts_get_dead_letter():
    notification_id = _notification("unsupported")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        notification = get_mvp_alert_notification(db, notification_id)
        mark_mvp_alert_notification_failed(db, notification, "first")
        notification = get_mvp_alert_notification(db, notification_id)
        mark_mvp_alert_notification_failed(db, notification, "second")
        notification = get_mvp_alert_notification(db, notification_id)
        failed = mark_mvp_alert_notification_failed(db, notification, "third")

    assert failed.attempt_count == 3
    assert failed.next_retry_at is None
    assert failed.dead_letter_at is not None


def test_sent_clears_next_retry():
    notification_id = _notification("dashboard")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        notification = get_mvp_alert_notification(db, notification_id)
        mark_mvp_alert_notification_failed(db, notification, "temporary")
        notification = get_mvp_alert_notification(db, notification_id)
        sent = mark_mvp_alert_notification_sent(db, notification)

    assert sent.status == "sent"
    assert sent.next_retry_at is None


def test_retryable_selection_only_returns_ready_items():
    ready_id = _notification("dashboard")
    future_id = _notification("dashboard")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        ready = get_mvp_alert_notification(db, ready_id)
        future = get_mvp_alert_notification(db, future_id)
        mark_mvp_alert_notification_failed(db, ready, "ready")
        mark_mvp_alert_notification_failed(db, future, "future")
        ready = get_mvp_alert_notification(db, ready_id)
        future = get_mvp_alert_notification(db, future_id)
        ready.next_retry_at = datetime.utcnow() - timedelta(seconds=1)
        future.next_retry_at = datetime.utcnow() + timedelta(hours=1)
        db.commit()
        retryable = list_retryable_mvp_alert_notifications(db, now=datetime.utcnow(), limit=20)

    ids = {item.id for item in retryable}
    assert ready_id in ids
    assert future_id not in ids


def test_retry_failed_endpoint_resets_and_delivers():
    notification_id = _notification("dashboard")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        notification = get_mvp_alert_notification(db, notification_id)
        mark_mvp_alert_notification_failed(db, notification, "temporary")
        notification = get_mvp_alert_notification(db, notification_id)
        notification.next_retry_at = datetime.utcnow() - timedelta(seconds=1)
        db.commit()

    response = client.post("/mvp/workers/notifications/retry-failed", json={"limit": 20, "channel": "dashboard"})

    assert response.status_code == 200
    body = response.json()
    assert body["retryable_count"] >= 1
    assert body["reset_count"] >= 1
    assert body["delivery_result"]["sent_count"] >= 1


def test_retry_service_returns_delivery_result():
    notification_id = _notification("dashboard")

    with SessionLocal() as db:
        from app.db.repositories import get_mvp_alert_notification

        notification = get_mvp_alert_notification(db, notification_id)
        mark_mvp_alert_notification_failed(db, notification, "temporary")
        notification = get_mvp_alert_notification(db, notification_id)
        notification.next_retry_at = datetime.utcnow() - timedelta(seconds=1)
        db.commit()
        result = retry_failed_mvp_notifications(db, limit=20, channel="dashboard")

    assert result.retryable_count >= 1
    assert result.delivery_result.sent_count >= 1
