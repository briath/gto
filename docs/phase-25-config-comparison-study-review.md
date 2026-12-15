# Phase 25: Config Comparison And Study Review

Phase 25 adds strategy comparison between solver configs and the first study-review workflow.

## Goal

After opening a solution detail, the user can compare the same spot against another solver config and mark spots for later study.

## Implemented

- Comparison endpoint:

```http
POST /spot-library/compare
```

- Comparison request:
  - `spot_id`
  - `base_config_id`
  - `compare_config_id`
- Comparison response:
  - base side summary
  - compare side summary
  - per-action EV/frequency deltas
  - text summary
- Action matching key:

```text
action_type + rounded amount
```

- Study mark table:
  - `spot_id`
  - `config_id`
  - `mark_type`
  - `note`
- Study mark endpoints:

```http
POST /study-marks
GET /study-marks
DELETE /study-marks/{mark_id}
```

- Supported mark types:
  - `review`
  - `hard`
  - `mistake`
  - `favorite`
- UI support in `SolutionDetailPanel`:
  - compare config selector
  - comparison delta table
  - study note input
  - mark buttons
  - current marks list and delete action

## Current Limits

- Only two configs can be compared at once.
- Deltas are action-level, not range-matrix-level.
- No spaced repetition scheduling yet.
- No user accounts or cloud sync.

## Phase 26 Follow-Up

Phase 26 added a review queue built from study marks, with filters and a simple drill workflow.
