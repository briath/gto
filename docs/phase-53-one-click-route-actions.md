# Phase 53: One-Click Route Actions

Goal: make route decisions executable from the UI.

## Endpoint

`POST /knowledge-base/spot-route-action`

The request extends the Real Answer payload with:

- `action`: one of the supported route actions.

The endpoint recalculates the current route first, then executes the action only if it is allowed for that route.

## Supported Actions

- `get_real_answer`: fetches the exact Real Answer for primary or active branch routes.
- `queue_exact_solve`: creates an exact solve job.
- `use_similar_with_warning`: fetches a similar-library answer with warning semantics.
- `create_branch_candidate`: returns a branch candidate draft.
- `show_unsupported`: returns the unsupported reason.

## Blocking Rules

Actions are blocked when they do not match the current route.

Examples:

- unsupported spot cannot run `get_real_answer`;
- missing branch cannot pretend to be an exact answer;
- exact route can fetch the answer or queue a fresh exact solve;
- similar route can show a similar answer, queue exact solve, or prepare a branch candidate.

## Frontend Flow

1. User enters a poker spot.
2. User clicks `Проверить ветку`.
3. UI receives a route decision.
4. UI shows route-specific buttons.
5. Clicking a button calls `POST /knowledge-base/spot-route-action`.
6. Response updates Real Answer, solve job, or candidate branch state.

## Why It Matters

The application now behaves like an interactive routing assistant:

- it explains the route;
- offers the right next action;
- executes that action;
- keeps the UI state synchronized with answers/jobs/candidate drafts.
