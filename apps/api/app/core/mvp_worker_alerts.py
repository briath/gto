from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

from sqlalchemy.orm import Session

from app.db.repositories import list_mvp_run_jobs, list_mvp_worker_alert_states, list_mvp_worker_statuses, list_stuck_mvp_run_jobs
from app.models.schemas import MvpWorkerAlert, MvpWorkerAlertResponse


_SEVERITY_RANK = {"critical": 0, "warning": 1, "info": 2}


def build_mvp_worker_alerts(
    db: Session,
    *,
    stale_worker_seconds: int = 120,
    stuck_job_seconds: int = 300,
    limit: int = 50,
    include_snoozed: bool = False,
    include_resolved: bool = False,
    assigned_to: str | None = None,
    only_unassigned: bool = False,
) -> MvpWorkerAlertResponse:
    safe_stale_worker_seconds = max(30, min(int(stale_worker_seconds), 86400))
    safe_stuck_job_seconds = max(30, min(int(stuck_job_seconds), 86400))
    safe_limit = max(1, min(int(limit), 200))
    now = datetime.utcnow()
    alerts: List[MvpWorkerAlert] = []

    worker_cutoff = now - timedelta(seconds=safe_stale_worker_seconds)
    for worker in list_mvp_worker_statuses(db, limit=100):
        if worker.status == "running" and worker.last_heartbeat_at and worker.last_heartbeat_at < worker_cutoff:
            age = int((now - worker.last_heartbeat_at).total_seconds())
            alerts.append(MvpWorkerAlert(
                alert_id=f"worker-stale-{worker.worker_id}",
                severity="critical",
                category="worker",
                title="Worker heartbeat is stale",
                message=f"Worker {worker.worker_id} has not heartbeat for {age}s.",
                worker_id=worker.worker_id,
                action_label="Inspect worker",
                action_hint="Check the worker process and recent MVP run events.",
                created_at=now,
            ))

    run_jobs = list_mvp_run_jobs(db, limit=max(safe_limit * 4, 50))
    cancel_cutoff = now - timedelta(seconds=safe_stuck_job_seconds)
    for run in run_jobs:
        if run.status == "failed":
            alerts.append(MvpWorkerAlert(
                alert_id=f"run-failed-{run.id}",
                severity="critical",
                category="run_job",
                title="MVP run job failed",
                message=run.error or f"Run job {run.id} failed.",
                run_id=run.id,
                action_label="Open timeline",
                action_hint="Inspect run events and the stored error before retrying.",
                created_at=now,
            ))
        if run.status == "running" and run.cancel_requested and run.cancel_requested_at and run.cancel_requested_at < cancel_cutoff:
            age = int((now - run.cancel_requested_at).total_seconds())
            alerts.append(MvpWorkerAlert(
                alert_id=f"cancel-pending-{run.id}",
                severity="warning",
                category="cancel",
                title="Cancel request is still pending",
                message=f"Run job {run.id} has had cancellation pending for {age}s.",
                run_id=run.id,
                action_label="Open timeline",
                action_hint="Check whether the worker is stuck inside a long solver chunk.",
                created_at=now,
            ))

    stuck_jobs = list_stuck_mvp_run_jobs(db, max_age_seconds=safe_stuck_job_seconds, limit=safe_limit, now=now)
    if stuck_jobs:
        alerts.append(MvpWorkerAlert(
            alert_id="recovery-available",
            severity="warning",
            category="recovery",
            title="Stuck MVP run jobs can be recovered",
            message=f"{len(stuck_jobs)} stuck run job(s) are eligible for recovery.",
            action_label="Recover stuck",
            action_hint="Preview recovery, then apply it if the worker process is no longer active.",
            created_at=now,
        ))
    for run in stuck_jobs:
        severity = "critical" if run.status == "running" else "warning"
        category = "run_job" if run.status == "running" else "queue"
        title = "Running run job appears stale" if run.status == "running" else "Queued run job has expired claim"
        alerts.append(MvpWorkerAlert(
            alert_id=f"stuck-{run.status}-{run.id}",
            severity=severity,
            category=category,
            title=title,
            message=f"Run job {run.id} is {run.status} with stale heartbeat or expired claim.",
            run_id=run.id,
            action_label="Open timeline",
            action_hint="Inspect the timeline or use stuck job recovery.",
            created_at=now,
        ))

    alerts = _apply_alert_states(
        db,
        alerts,
        now=now,
        include_snoozed=include_snoozed,
        include_resolved=include_resolved,
        assigned_to=assigned_to,
        only_unassigned=only_unassigned,
    )
    alerts.sort(key=lambda item: (_SEVERITY_RANK[item.severity], item.created_at, item.alert_id))
    alerts = alerts[:safe_limit]
    return MvpWorkerAlertResponse(
        alerts=alerts,
        total_count=len(alerts),
        critical_count=sum(1 for item in alerts if item.severity == "critical"),
        warning_count=sum(1 for item in alerts if item.severity == "warning"),
        info_count=sum(1 for item in alerts if item.severity == "info"),
    )


def _apply_alert_states(
    db: Session,
    alerts: List[MvpWorkerAlert],
    *,
    now: datetime,
    include_snoozed: bool,
    include_resolved: bool,
    assigned_to: str | None,
    only_unassigned: bool,
) -> List[MvpWorkerAlert]:
    states = {state.alert_id: state for state in list_mvp_worker_alert_states(db, [alert.alert_id for alert in alerts])}
    visible: List[MvpWorkerAlert] = []
    for alert in alerts:
        state = states.get(alert.alert_id)
        if state is None:
            visible.append(alert)
            continue

        state_status = state.status if state.status in {"open", "acknowledged", "snoozed", "resolved"} else "open"
        is_snoozed = bool(state_status == "snoozed" and state.snoozed_until and state.snoozed_until > now)
        if state_status == "snoozed" and not is_snoozed:
            state_status = "open"

        if is_snoozed and not include_snoozed:
            continue
        if state_status == "resolved" and not include_resolved:
            continue
        if assigned_to and state.assigned_to != assigned_to:
            continue
        if only_unassigned and state.assigned_to:
            continue

        alert.state_status = state_status
        alert.acknowledged_at = state.acknowledged_at
        alert.acknowledged_by = state.acknowledged_by
        alert.snoozed_until = state.snoozed_until
        alert.assigned_to = state.assigned_to
        alert.assigned_at = state.assigned_at
        alert.assigned_by = state.assigned_by
        alert.note = state.note
        alert.is_snoozed = is_snoozed
        alert.is_acknowledged = bool(state_status in {"acknowledged", "snoozed", "resolved"} and state.acknowledged_at)
        visible.append(alert)
    return visible
