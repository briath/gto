# Phase 45: Primary Rollback And Expansion Gates

Phase 45 adds safety controls around the active knowledge base.

## Goal

Before growing the solution base again, the app should know whether the current primary build is safe. If it is broken, expansion should stop. If a new primary is bad, the app should be able to roll back to the previous primary.

## New API

Rollback to the previous primary:

```http
POST /knowledge-base/primary/rollback
```

```json
{
  "reason": "Audit failed after expansion activation"
}
```

List recent KB events:

```http
GET /knowledge-base/events?limit=20
```

Events include:

- `build_created`;
- `primary_activated`;
- `primary_audit`;
- `primary_rollback`;
- `expansion_blocked`.

## Expansion Gate

Creating an expansion scope now checks the primary audit first.

Rules:

- `healthy`: expansion is allowed.
- `warning`: expansion is allowed, but the UI should show the warning.
- `broken`: expansion is blocked unless the request explicitly sets `allow_broken_primary=true`.

The guard currently applies to scope ids containing `expansion`.

## Rollback Rules

Rollback is allowed only when:

- exactly one current primary exists;
- current primary has `activated_from_build_id`;
- the previous build exists;
- the previous build is not archived;
- the previous build readiness is `ready_for_activation`.

Rollback updates primary flags only; it does not delete or archive builds.

## UI

The Knowledge Base panel now shows:

- audit status;
- expansion gate status;
- rollback button;
- recent KB events.

Use `Аудит primary` before expansion, and `Rollback primary` if the latest primary should be reverted.

## Current Workflow

1. Run `Аудит primary`.
2. Confirm `Expansion gate: allowed`.
3. Create the next expansion build.
4. Solve it in chunks.
5. Activate only after readiness is `ready_for_activation`.
6. Run audit again.
7. Roll back if audit becomes `broken`.
