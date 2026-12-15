# Phase 63: Candidate Plan Queue

Goal: show which saved branch-candidate plans are ready to promote and which ones still need work.

## Endpoint

```http
POST /knowledge-base/branch-candidate-plan-queue
```

Example:

```json
{
  "config_id": "solver-config-id",
  "include_promoted": false,
  "include_rejected": false,
  "limit": 25
}
```

## Readiness States

- `ready`: candidate has a saved plan and promotion preview is promotable.
- `blocked`: candidate has a plan, but preview validation blocks promotion.
- `needs_plan`: candidate has no saved promotion preset or overrides.
- `already_promoted`: candidate already has a promoted build.

## Recommended Actions

- `promote`: create a KB build from the saved plan.
- `run_build`: continue the candidate build workflow.
- `save_plan`: choose a preset, tune overrides, and save the plan.
- `inspect`: review warnings before continuing.

## UI Workflow

1. Open Knowledge Base.
2. Select a solver config.
3. Click `Load plan queue`.
4. Promote `ready` candidates.
5. Use `Recommend preset` for `needs_plan` candidates.
6. Inspect warnings for `blocked` candidates.
7. Enable promoted candidates when you want to continue build execution.

## Why This Matters

The plan queue turns candidate backlog management into an operator checklist. Instead of searching through individual candidates, the app tells the user which branches are ready, blocked, missing plans, or already promoted.
