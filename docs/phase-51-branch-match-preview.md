# Phase 51: Branch Match Preview

Goal: make manual spot input branch-aware before the user asks for a full Real Answer.

## What was added

- Backend endpoint: `POST /knowledge-base/branch-match-preview`.
- Request shape: the same payload as `POST /real-answer`.
- Response explains whether the current spot has:
  - exact solved primary/active branch coverage;
  - an unsolved exact branch shape;
  - only a similar branch;
  - no matching branch;
  - unsupported input.
- Web UI button in Real Answer panel: `Проверить ветку`.

## Status meanings

- `exact_match`: exact solved spot exists and can be used through Real Answer.
- `queued_or_unsolved`: branch shape exists, but this exact spot is not solved yet.
- `similar_branch_available`: no exact branch, but a nearby branch can be shown with a warning.
- `missing_branch`: no ready branch matches this shape.
- `unsupported_spot`: current solver scope does not support this input.

## Why this matters

The app can now explain the route before answering:

- use exact library answer;
- queue exact solve;
- use similar branch carefully;
- create a new branch candidate;
- reject unsupported spots clearly.
