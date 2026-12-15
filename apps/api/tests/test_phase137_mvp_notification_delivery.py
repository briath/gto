from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.mvp_notification_delivery import deliver_mvp_notification, deliver_queued_mvp_notifications
from app.db.repositories import create_mvp_alert_notification
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)


def _notification(channel: str = "dashboard", status: str = "queued") -> int:
    dedupe = f"phase137:{uuid4().hex}:{channel}"
    with SessionLocal() as db:
        row = create_mvp_alert_notification(
            db,
            alert_id=f"phase137-{uuid4().hex[:8]}",
            notification_type="critical_alert",
            severity="critical",
            recipient="dashboard",
            channel=channel,
            dedupe_key=dedupe,
            message="phase 137 delivery",
            metadata={"phase": 137},
        )
        assert row is not None
        if status != "queued":
            row.status = status
            db.commit()
            db.refresh(row)
        return row.id


def test_dashboard_channel_marks_queued_notification_sent():
    notification_id = _notification("dashboard")

    with SessionLocal() as db:
        item = deliver_mvp_notification(db, notification_id)

    assert item.delivered is True
    assert item.status_before == "queued"
    assert item.status_after == "sent"


def test_log_channel_marks_queued_notification_sent():
    notification_id = _notification("log")

    with SessionLocal() as db:
        item = deliver_mvp_notification(db, notification_id)

    assert item.delivered is True
    assert item.channel == "log"
    assert item.status_after == "sent"


def test_unsupported_channel_is_skipped():
    notification_id = _notification("unsupported")

    with SessionLocal() as db:
        item = deliver_mvp_notification(db, notification_id)

    assert item.delivered is False
    assert item.status_after == "skipped"
    assert "unsupported_channel" in (item.error or "")


def test_bulk_delivery_respects_limit():
    first = _notification("dashboard")
    second = _notification("dashboard")

    with SessionLocal() as db:
        result = deliver_queued_mvp_notifications(db, limit=1, channel="dashboard")

    delivered_ids = {item.notification_id for item in result.items}
    assert result.processed_count == 1
    assert len(delivered_ids.intersection({first, second})) == 1


def test_already_sent_notification_is_not_redelivered():
    notification_id = _notification("dashboard", status="sent")

    with SessionLocal() as db:
        item = deliver_mvp_notification(db, notification_id)

    assert item.delivered is False
    assert item.status_before == "sent"
    assert item.status_after == "sent"


def test_bulk_and_single_delivery_endpoints():
    first = _notification("dashboard")
    second = _notification("dashboard")

    single = client.post(f"/mvp/workers/notifications/{first}/deliver")
    bulk = client.post("/mvp/workers/notifications/deliver", json={"limit": 10, "channel": "dashboard"})

    assert single.status_code == 200
    assert single.json()["sent_count"] == 1
    assert bulk.status_code == 200
    assert any(item["notification_id"] == second and item["status_after"] == "sent" for item in bulk.json()["items"])
