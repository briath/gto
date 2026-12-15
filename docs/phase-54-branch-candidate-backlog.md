# Phase 54: Branch Candidate Backlog

Goal: persist missing branch opportunities instead of returning only a temporary draft.

## What Was Added

- Table: `knowledge_base_branch_candidates`.
- Endpoint: `POST /knowledge-base/branch-candidates`.
- Endpoint: `GET /knowledge-base/branch-candidates`.
- Endpoint: `GET /knowledge-base/branch-candidates/{candidate_id}`.
- Endpoint: `PATCH /knowledge-base/branch-candidates/{candidate_id}`.
- Route action `create_branch_candidate` now saves a backlog row.
- Knowledge Base UI shows `Branch candidates`.

## Candidate Statuses

- `draft`: candidate exists but is not ready for planning.
- `planned`: candidate is in the expansion backlog.
- `promoted`: candidate has been turned into a real KB build.
- `rejected`: candidate should not be reused by deduplication.

## Deduplication

The backend reuses an existing candidate when these fields match:

- `position_family`;
- `street`;
- `stack_depth`;
- `action_line`;
- status is not `rejected`.

This keeps repeated clicks from polluting the expansion backlog.

## Future Promotion Flow

Later phases can promote a candidate into:

1. a concrete spot-pack request;
2. a KB build;
3. a controlled solve run;
4. an active branch after validation.

Phase 54 only stores the backlog item and shows it in the UI.
