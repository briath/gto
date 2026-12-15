from __future__ import annotations

import time
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.core.mvp_alert_notifications import build_mvp_alert_notifications
from app.db.repositories import (
    get_or_create_mvp_notification_scheduler_state,
    mark_mvp_notification_scheduler_failed,
    mark_mvp_notification_scheduler_finished,
    mark_mvp_notification_scheduler_running,
    mark_mvp_notification_scheduler_stopped,
)


def run_notification_scheduler_once(
    db: Session,
    *,
    scheduler_id: str = "dashboard-scheduler",
    recipient: str = "dashboard",
    channel: str = "dashboard",
    limit: int = 50,
    interval_seconds: int = 30,
    builder: Optional[Callable[..., tuple[list, int]]] = None,
) -> tuple:
    state = get_or_create_mvp_notification_scheduler_state(db, scheduler_id, interval_seconds=interval_seconds)
    mark_mvp_notification_scheduler_running(
        db,
        state,
        interval_seconds=interval_seconds,
        metadata={"recipient": recipient, "channel": channel, "limit": limit},
    )
    try:
        build_fn = builder or build_mvp_alert_notifications
        notifications, skipped_count = build_fn(db, recipient=recipient, channel=channel, limit=limit)
        state = mark_mvp_notification_scheduler_finished(
            db,
            state,
            created_count=len(notifications),
            skipped_count=skipped_count,
        )
        return state, notifications, skipped_count
    except Exception as exc:
        state = mark_mvp_notification_scheduler_failed(db, state, str(exc))
        raise


def stop_notification_scheduler(db: Session, *, scheduler_id: str = "dashboard-scheduler"):
    state = get_or_create_mvp_notification_scheduler_state(db, scheduler_id)
    return mark_mvp_notification_scheduler_stopped(db, state)


def run_notification_scheduler_loop(
    session_factory,
    *,
    scheduler_id: str = "dashboard-scheduler",
    recipient: str = "dashboard",
    channel: str = "dashboard",
    limit: int = 50,
    interval_seconds: int = 30,
    max_runs: int = 0,
) -> int:
    runs = 0
    while True:
        with session_factory() as db:
            state = get_or_create_mvp_notification_scheduler_state(db, scheduler_id, interval_seconds=interval_seconds)
            if state.status == "stopped":
                return runs
            run_notification_scheduler_once(
                db,
                scheduler_id=scheduler_id,
                recipient=recipient,
                channel=channel,
                limit=limit,
                interval_seconds=interval_seconds,
            )
        runs += 1
        if max_runs and runs >= max_runs:
            return runs
        time.sleep(max(1, int(interval_seconds)))
