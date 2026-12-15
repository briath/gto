# Phase 131 - MVP Worker Alerts

Phase 131 adds an alert layer above MVP workers, run jobs, recovery, and cancellation states.

## Why This Phase Exists

The dashboard already shows jobs, workers, progress, events, and live polling. What was missing was a compact operator signal: which problems need attention right now, how severe they are, and what action is likely next.

## Implemented

- Backend alert builder for:
  - stale running workers;
  - failed run jobs;
  - expired queued claims;
  - stale running jobs;
  - cancel requests that have not completed;
  - recovery candidates.
- API endpoint `GET /mvp/workers/alerts`.
- Severity counters:
  - `critical_count`;
  - `warning_count`;
  - `info_count`.
- Stable alert ids for UI refresh and future deduplication.
- Action hints for operator flows such as timeline inspection and recovery preview.
- Dashboard worker alert panel.
- Live refresh now updates alerts together with jobs, workers, and events.
- Alert panel actions:
  - refresh alerts;
  - preview stuck-job recovery;
  - open run-job timeline.
- Focused backend tests in `apps/api/tests/test_phase131_mvp_worker_alerts.py`.

## Alert Philosophy

Alerts do not mutate state by themselves. They only summarize the current operational risk and point the operator toward a safe action. Recovery still runs through the existing explicit recovery endpoint, with dry-run preview available first.

## Still Not Supported

- Browser notifications.
- Alert acknowledgement/snooze.
- Persistent alert history table.
- Per-user alert preferences.
- Websocket push delivery.
