# Phase 78 - Manual Event Review

Phase 78 adds a review surface for manual action events.

## Backend

New endpoint:

```http
GET /knowledge-base/manual-action-events
```

Filters:

- `limit`;
- `actor`;
- `action`;
- `from_approval`;
- `candidate_id`;
- `build_id`.

Response includes:

- events;
- actor counts;
- action counts;
- total count.

## Frontend

New route:

```text
/kb/manual-events
```

The page shows:

- filters;
- total event count;
- actor distribution;
- action distribution;
- event table with created time, actor, action, event type, candidate, build, approval, and message.

## Investigation Links

- Approval detail links to manual events filtered by approval.
- Actor values in approval timeline link to manual events filtered by actor.
- Candidate/build/approval IDs in manual event review link back to their detail pages.

## Why This Matters

Actor attribution is only useful if it can be searched. Phase 78 turns manual action events into a reviewable operator log:

```text
who -> what -> when -> approval/candidate/build context
```

## Still Not Supported

- Date range filters.
- Pagination beyond limit.
- Server-side JSON metadata indexes.
- CSV/export reports.
