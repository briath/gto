# Drill Sessions

Drill sessions are saved training runs built from drill recommendations.

## Create Session

```http
POST /study-review/drills/sessions
```

```json
{
  "recommendation_request": {
    "period": "30d",
    "mark_types": ["mistake", "hard", "review"],
    "streets": [],
    "action_lines": [],
    "range_profiles": [],
    "include_done": false,
    "limit": 20
  }
}
```

The response contains session metadata, frozen items, the current pending item, and summary.

## Read Session

```http
GET /study-review/drills/sessions/{session_id}
```

Use this to restore a session after refresh.

## Answer Item

```http
POST /study-review/drills/sessions/{session_id}/items/{item_id}/answer
```

```json
{
  "selected_action": "bet",
  "selected_amount": 4.5
}
```

The answer is graded against the saved solver `recommended_action`.
If there is no saved solution, the item is marked `ungraded`.

## Skip Item

```http
POST /study-review/drills/sessions/{session_id}/items/{item_id}/skip
```

Skipping moves the session to the next pending item.

## Current Grading Rules

- Action type must match.
- If the solver action has a positive amount, selected amount must be within 15% or 0.25bb.
- Missing solver recommendation means ungraded.
- Session is completed when every item is answered or skipped.
