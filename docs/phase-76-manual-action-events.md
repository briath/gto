# Phase 76 - Manual Action Events

Phase 76 records manual detail-page confirmations as knowledge-base events.

## Why This Matters

Phase 75 added confirmation modals before dangerous actions. Phase 76 makes those confirmations auditable: the app records intent before running promote/build actions.

## Implemented

- New endpoint:

```http
POST /knowledge-base/manual-action-events
```

- Supported actions:
  - `candidate_promote`;
  - `candidate_build_run`;
  - `build_run`.
- Event types:
  - `candidate_manual_promote_confirmed`;
  - `candidate_manual_build_run_confirmed`;
  - `manual_build_run_confirmed`.
- Confirmation text validation:
  - `PROMOTE` for candidate promote;
  - `RUN` for run actions.
- Required id validation:
  - `candidate_id` for candidate actions;
  - `build_id` for build run.
- Event metadata stores:
  - action;
  - candidate/build ids;
  - approval/candidate context;
  - run mode;
  - max items;
  - typed confirmation text;
  - modal checks;
  - `source=detail_page_confirmation`.
- Candidate/build detail pages record the manual event before executing the dangerous action.
- If event recording fails, the action does not execute.
- Approval detail can see manual events when `from_approval` contains the approval token.

## Operator Meaning

The dangerous action chain is now:

```text
confirm modal -> manual event recorded -> action executes -> downstream events appear
```

This gives audit approval timelines a clearer story when an operator investigates what happened after an approval diff.

## Still Not Supported

- User identity/actor attribution.
- Server-issued confirmation tokens.
- Confirmation history table separate from KB events.
- Manual event export reports.
