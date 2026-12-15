# Phase 75 - Action Confirmations

Phase 75 adds confirmation and safety checks for state-changing candidate/build actions.

## Implemented

- Shared `ConfirmActionModal` component.
- Candidate promote requires confirmation.
- Candidate promote requires typing `PROMOTE`.
- Candidate build run requires confirmation.
- Candidate build run requires typing `RUN`.
- Build detail run requires confirmation.
- Build detail run requires typing `RUN`.
- Modal checks support:
  - `ok`;
  - `warning`;
  - `blocked`.
- Blocked checks disable the confirm button.
- Existing `isBusy` state still prevents double-submit after confirm.

## Candidate Promote Checks

- Solver config selected.
- Promotion preview status.
- Candidate status.
- Existing promoted build link.

## Candidate Run Checks

- Promoted build exists.
- Build status loaded.
- Readiness can continue.
- Run mode and max items.

## Build Run Checks

- Batch exists.
- Build is not archived.
- Readiness loaded.
- Readiness can continue.
- Max items.

## Why This Matters

Bulk workflows already have audit-token protection. Phase 75 brings similar human-intent friction to manual detail-page actions that can create builds or run solver work.

## Still Not Supported

- Server-side confirmation tokens for manual actions.
- Per-user actor attribution.
- Confirmation history log.
- Modal keyboard shortcuts beyond native browser focus behavior.
