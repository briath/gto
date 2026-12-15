# Phase 130 - MVP Live Auto Refresh

Phase 130 makes the MVP Dashboard behave like a lightweight live operator panel.

## Why This Phase Exists

The dashboard can show run jobs, workers, progress, and event timelines, but before this phase the operator had to manually refresh. Polling is enough for the current MVP and keeps the implementation simpler than websocket streaming.

## Implemented

- Lightweight worker-surface refresh for:
  - MVP run jobs
  - worker statuses
  - recent MVP run events
  - selected run-job timeline
- Live refresh toggle.
- Refresh interval controls:
  - `5s`
  - `10s`
  - `30s`
- Active/idle indicator.
- Last auto-refresh timestamp.
- Refreshing indicator.
- Overlapping request guard through an in-flight ref.
- Manual refresh reuses the same lightweight refresh path.

## Polling Behavior

When live refresh is enabled:

- active dashboard polls at the selected interval;
- idle dashboard polls no more frequently than 30 seconds;
- selected run-job timelines are refreshed together with jobs/workers/events;
- heavy readiness/coverage/gate endpoints are not polled.

The dashboard is considered active when there are queued/running jobs, a running worker, or a selected run timeline.

## Still Not Supported

- Websocket/live server push.
- Browser notifications for failures.
- Per-event pagination in the UI.
- User-persisted live refresh preferences.
