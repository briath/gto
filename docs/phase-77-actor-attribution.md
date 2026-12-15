# Phase 77 - Actor Attribution

Phase 77 adds operator labels to manual action audit events.

## Why This Matters

Phase 76 records what was confirmed. Phase 77 records who confirmed it. This is not full authentication yet, but it gives the audit trail useful operator attribution.

## Implemented

- `KnowledgeBaseManualActionEventRequest.actor`.
- Actor normalization:
  - trim whitespace;
  - empty values become `unknown_operator`;
  - max length is 80 characters.
- Manual action metadata includes `actor`.
- Default manual action messages include the actor.
- Frontend operator label helper backed by `localStorage`.
- Shared `OperatorLabelControl`.
- Candidate detail sends actor for:
  - candidate promote;
  - candidate build run.
- Build detail sends actor for:
  - build run.
- Approval detail event timeline shows an `Actor` column from event metadata.

## Storage

Frontend stores the operator label in:

```text
localStorage["pokerbot.operatorLabel"]
```

Default value:

```text
local_operator
```

## Important Limitation

The actor is a user-entered label, not an authenticated identity. It is useful for local/operator workflows, but it should be replaced or backed by real auth before multi-user production deployment.

## Still Not Supported

- Authentication-backed user identity.
- Role-based action authorization.
- Immutable actor/session signing.
- Actor filtering in event history.
