# Phase 56: Candidate Promote Build

Goal: turn a branch candidate backlog item into a real Knowledge Base build.

## Endpoint

`POST /knowledge-base/branch-candidates/{candidate_id}/promote`

Request:

```json
{
  "config_id": "cfg_...",
  "name": "BTN vs BB Flop 20bb candidate",
  "auto_run": false,
  "max_items": 5
}
```

## Promotion Flow

1. Load candidate.
2. Validate solver config.
3. Run candidate promotion preview.
4. Block if `can_promote=false`.
5. Generate spot-pack items.
6. Create or reuse the spot pack.
7. Create a batch solve job.
8. Create a KB build with scope `candidate:{candidate_id}`.
9. Mark candidate as `promoted`.
10. Store `promoted_build_id`.

## Idempotency

If the candidate is already promoted and its build exists, the endpoint returns the existing build with:

```json
{
  "created": false,
  "message": "Candidate already promoted."
}
```

This prevents duplicate builds from repeated clicks.

## Auto Run

When `auto_run=true`, the created build immediately runs through the existing KB build runner.

Use `max_items` to keep the first run small.

## Important Rule

Promotion does not activate the build as primary. The build still needs solving, validation, readiness checks, and branch activation decisions.
