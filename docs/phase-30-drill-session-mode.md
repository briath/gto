# Phase 30: Drill Session Mode

Phase 30 turns drill recommendations into a real training session.

## Why

Phase 29 can choose the spots worth training. Phase 30 freezes those spots into a session, lets the user answer one spot at a time, grades the answer against the saved solver recommendation, and tracks session progress.

## Backend

New tables:

- `drill_sessions`
- `drill_session_items`

New endpoints:

```http
POST /study-review/drills/sessions
GET /study-review/drills/sessions/{session_id}
POST /study-review/drills/sessions/{session_id}/items/{item_id}/answer
POST /study-review/drills/sessions/{session_id}/items/{item_id}/skip
```

Supported now:

- Create a stable session from current drill recommendations.
- Read session state and current pending item.
- Answer an item with selected action and optional amount.
- Grade action against `recommended_action`.
- Use 15% amount tolerance for bet/raise sizes.
- Mark items as skipped.
- Complete the session when all items are answered or skipped.
- Return summary: answered, pending, skipped, correct, incorrect, ungraded, accuracy.

## Frontend

New panel:

```text
DrillSessionPanel
```

The panel shows:

- current board and hero cards;
- street and node context;
- action choices from saved solver evaluations;
- fallback action choices when no solution exists;
- answer reveal with expected solver action;
- session summary cards;
- review action buttons after answer.

## Still Not Supported

- Rich quiz history dashboard.
- EV-loss based scoring.
- AI explanations for wrong answers.
- Automatic mark creation after wrong answers.
- Keyboard shortcuts and polished quiz flow.
