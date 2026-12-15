# Phase 62: Candidate Promotion Plan

Goal: make each branch candidate remember how it should be promoted later.

## Stored Fields

Each candidate can now store:

- `promotion_preset_id`;
- `promotion_overrides`;
- `promotion_notes`.

This turns the candidate backlog into a real planning queue instead of a temporary UI form.

## Endpoint

```http
POST /knowledge-base/branch-candidates/{candidate_id}/promotion-plan
```

Example:

```json
{
  "preset_id": "small",
  "overrides": {
    "max_boards": 3,
    "hands_per_board": 2,
    "board_textures": ["dry", "wet"]
  },
  "notes": "Use after smoke passes"
}
```

The response is the updated candidate.

## Default Behavior

Promotion preview and promote now follow this priority:

1. Explicit request overrides.
2. Saved candidate promotion plan.
3. Built-in defaults.

That means a saved plan is used when the request only contains `config_id`, while manual request fields still win when the user intentionally changes the preview.

## UI Workflow

1. Open candidate promotion preview.
2. Request a preset recommendation.
3. Apply the recommendation.
4. Tune fields if needed.
5. Add notes.
6. Click `Save plan`.
7. Return later and preview/promote from the saved candidate plan.

## Why This Matters

Saved promotion plans make knowledge-base growth less impulsive. A candidate can be reviewed, sized, annotated, and parked until solver time is available.
