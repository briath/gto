# Phase 49: Activation Decision

Phase 49 separates a ready active branch from a build that should replace the primary.

## Current Builds

- current primary: `kb_8bc973f2432b4239`
- 40bb branch: `kb_8d27eeea8b004a30`

The 40bb branch is fully solved:

- solved: `48/48`
- failed: `0`
- validated: `48`
- EV-backed: `48`
- readiness: `ready_for_activation`

## Primary vs Active Branch

Primary means the default preferred source when multiple exact solutions could answer the same spot.

Active branch means a fully solved real EV-backed branch that Real Answer may use for exact matching, but that should not replace the default primary.

The 40bb branch is an active branch because it represents a different stack depth. It does not supersede the current 30bb primary.

## New API

```http
GET /knowledge-base/builds/{build_id}/activation-decision
```

Possible decisions:

- `activate_as_primary`
- `keep_as_active_branch`
- `pause_and_debug`
- `not_ready`

For `kb_8d27eeea8b004a30`, the decision is:

```json
{
  "decision": "keep_as_active_branch",
  "should_replace_primary": false
}
```

## Activation Guard

Cross-branch activation is blocked by default.

```http
POST /knowledge-base/builds/kb_8d27eeea8b004a30/activate
```

returns `400` unless the request explicitly includes:

```json
{
  "force_cross_branch_activation": true
}
```

Do not use the force flag unless you intentionally want the 40bb branch to become the default primary.

## Real Answer Routing

Exact-match routing remains the main rule:

- a 30bb exact spot can use the current 30bb primary;
- a 40bb exact spot can use the 40bb active branch;
- 30bb and 40bb spots do not replace each other because their `spot_id` differs.

## Next Step

Keep `kb_8d27eeea8b004a30` as an active coverage branch. The next roadmap expansion can target 20bb or the flop c-bet response branch.
