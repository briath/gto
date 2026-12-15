# Phase 129 - MVP Operator Timeline UI

Phase 129 turns the MVP run event log into a usable operator timeline in the dashboard.

## Why This Phase Exists

Phase 128 records lifecycle events, but a raw event feed is not enough for day-to-day operation. This phase adds UI for selecting a run job, reading its timeline, filtering event types, and inspecting metadata.

## Implemented

- Frontend API client helper:
  - `listMvpRunJobEvents(runId, limit)`
- MVP Dashboard state for:
  - selected run job
  - selected run events
  - event filter
  - event loading state
- Timeline button in the MVP run jobs table.
- Selected run highlighting.
- `MvpRunTimelinePanel` component.
- Timeline filters:
  - `all`
  - `claimed`
  - `started`
  - `progress`
  - `done`
  - `failed`
  - `cancel_requested`
  - `cancelled`
  - `recovered`
- Timeline rows show event type, run id, worker id, timestamp, message, and compact metadata JSON.
- Fallback to recent global MVP events when no run job is selected.

## Operator Flow

1. Open MVP Dashboard.
2. Click `Timeline` on a run job row.
3. Use event filters to inspect specific lifecycle steps.
4. Use `Refresh` to reload selected run events and recent global events.

## Still Not Supported

- Dedicated full-page operator console.
- Websocket/live event streaming.
- Server-side pagination in the timeline panel.
- Event retention controls.
