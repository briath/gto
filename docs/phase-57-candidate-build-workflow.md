# Phase 57: Candidate Build Workflow

Goal: manage a promoted branch candidate through solving, readiness, and activation decision.

## Endpoints

- `GET /knowledge-base/branch-candidates/{candidate_id}/build-status`
- `POST /knowledge-base/branch-candidates/{candidate_id}/build-run`
- `GET /knowledge-base/branch-candidates/{candidate_id}/activation-decision`

## Next Actions

- `promote_first`: candidate has not been promoted to a KB build.
- `run_smoke`: build exists but has no solved items.
- `run_next_chunk`: smoke/chunk has started and more queued work remains.
- `inspect_failures`: build has failed items or blocking quality issues.
- `check_readiness`: build has enough progress to inspect readiness.
- `request_activation_decision`: build is ready and activation decision should be requested.
- `ready_for_activation`: activation decision is available for a ready build.
- `done`: reserved for future completed branch workflows.

## Run Modes

- `smoke`: `max_items=1`, `stop_on_error=true`.
- `chunk`: default `max_items=10`, retries failed items, continues on error.
- `full`: default `max_items=200`, retries failed items, continues on error.

## UI Flow

After candidate promotion:

1. Check candidate build status.
2. Run smoke.
3. Run controlled chunks.
4. Review readiness.
5. Request activation decision.

Activation is still manual. A promoted candidate build is not made primary or active automatically.
