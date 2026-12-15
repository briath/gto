# Phase 26: Review Queue And Study Drill

Phase 26 turns study marks into a usable review queue.

## Goal

After marking a spot as `review`, `hard`, `mistake`, or `favorite`, the user can load a queue, open details, and apply a review action.

## Implemented

- `study_marks` fields:
  - `status`
  - `last_reviewed_at`
  - `review_count`
  - `next_review_at`
- SQLite migration safety for the new columns.
- Queue endpoint:

```http
POST /study-review/queue
```

- Review action endpoint:

```http
POST /study-review/{mark_id}/action
```

- Review actions:
  - `done`
  - `again`
  - `later`
  - `archive`
- Queue item includes:
  - mark
  - full solution detail context
  - `due_now`
- Queue ordering:
  - due marks first
  - `mistake`
  - `hard`
  - `review`
  - `favorite`
  - older updated marks first
- Frontend component:
  - `ReviewQueuePanel`
- The review queue can open the same `SolutionDetailPanel` used by search results.

## Current Limits

- Scheduling is simple and rule-based.
- No SM-2 spaced repetition algorithm yet.
- No calendar/statistics view yet.
- No automatic leak detection yet.

## Phase 27 Follow-Up

Phase 27 added review statistics and filters: reviewed count by day, hard/mistake distribution, and a simple study progress dashboard.
