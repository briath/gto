from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.mvp_notification_delivery import deliver_queued_mvp_notifications
from app.db.repositories import list_retryable_mvp_alert_notifications, reset_mvp_alert_notification_for_retry
from app.models.schemas import MvpNotificationRetryResponse


def retry_failed_mvp_notifications(
    db: Session,
    *,
    limit: int = 20,
    channel: Optional[str] = None,
    now: Optional[datetime] = None,
) -> MvpNotificationRetryResponse:
    retryable = list_retryable_mvp_alert_notifications(db, now=now, limit=limit, channel=channel)
    reset_count = 0
    for notification in retryable:
        reset_mvp_alert_notification_for_retry(db, notification)
        reset_count += 1
    delivery_result = deliver_queued_mvp_notifications(db, limit=limit, channel=channel)
    return MvpNotificationRetryResponse(
        retryable_count=len(retryable),
        reset_count=reset_count,
        delivery_result=delivery_result,
    )
