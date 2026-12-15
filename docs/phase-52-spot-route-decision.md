# Phase 52: Spot Route Decision

Goal: turn branch preview into a concrete next action for manual spot input.

## Endpoint

`POST /knowledge-base/spot-route-decision`

The request uses the same payload as `POST /real-answer`.

## Routes

- `use_exact_answer`: exact solved spot exists in the primary branch.
- `use_active_branch_answer`: exact solved spot exists in an active branch.
- `queue_exact_solve`: the branch shape exists, but the exact spot is not solved.
- `use_similar_with_warning`: no exact branch exists, but a similar branch can guide the answer.
- `create_branch_candidate`: no ready branch matches the spot shape.
- `unsupported`: current solver scope cannot handle the input.

## Response Purpose

The response tells the frontend:

- whether the app can answer now;
- what the primary action should be;
- which secondary actions make sense;
- why that route was selected;
- which branch is involved;
- what branch candidate should be created later;
- whether an exact solve job was queued.

## Frontend Behavior

The Real Answer panel now shows an actionable route block after `Проверить ветку`.

Typical flows:

- exact match: show `get_real_answer`;
- active branch match: show answer availability with medium confidence;
- unsolved exact shape: queue exact solve;
- similar branch: allow answer with warning;
- missing branch: prepare candidate branch;
- unsupported: explain why no route is available.
