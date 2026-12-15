from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.mvp_worker_alerts import build_mvp_worker_alerts
from app.db.repositories import create_mvp_alert_notification
from app.models.schemas import MvpWorkerAlert


def build_mvp_alert_notifications(
    db: Session,
    *,
    recipient: str = "dashboard",
    channel: str = "dashboard",
    limit: int = 50,
) -> Tuple[list, int]:
    safe_limit = max(1, min(int(limit), 200))
    alerts = build_mvp_worker_alerts(db, limit=safe_limit, include_snoozed=False)
    created = []
    skipped_count = 0
    for alert in alerts.alerts:
        candidates = _notification_candidates(alert, recipient)
        for notification_type, message in candidates:
            dedupe_key = f"{alert.alert_id}:{notification_type}:{recipient}"
            notification = create_mvp_alert_notification(
                db,
                alert_id=alert.alert_id,
                notification_type=notification_type,
                severity=alert.severity,
                recipient=recipient,
                channel=channel,
                dedupe_key=dedupe_key,
                message=message,
                metadata={
                    "run_id": alert.run_id,
                    "worker_id": alert.worker_id,
                    "category": alert.category,
                    "assigned_to": alert.assigned_to,
                    "state_status": alert.state_status,
                },
            )
            if notification is None:
                skipped_count += 1
            else:
                created.append(notification)
            if len(created) >= safe_limit:
                return created, skipped_count
    return created, skipped_count


def _notification_candidates(alert: MvpWorkerAlert, recipient: str) -> List[tuple[str, str]]:
    candidates: List[tuple[str, str]] = []
    if alert.severity == "critical":
        owner = alert.assigned_to or "unassigned"
        candidates.append(("critical_alert", f"Critical {alert.category} alert: {alert.title}. Owner: {owner}."))
    if alert.assigned_to == recipient:
        candidates.append(("assigned", f"Assigned to {recipient}: {alert.title}."))
    if alert.alert_id.startswith("run-failed-"):
        candidates.append(("failed_run_job", f"Failed MVP run job: {alert.message}"))
    if alert.alert_id.startswith("worker-stale-"):
        candidates.append(("stale_worker", f"Stale worker: {alert.message}"))
    return candidates
