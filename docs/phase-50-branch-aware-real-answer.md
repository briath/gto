# Phase 50: Branch-Aware Real Answer

Phase 50 turns ready knowledge-base builds into explicit coverage branches.

## Branch

A branch is a ready build mapped to a poker coverage slice:

- position family;
- street;
- stack depth;
- action line;
- range profile.

Example branch keys:

- `BTN_vs_BB:flop:30bb:check_to_ip_single_raised_pot`
- `BTN_vs_BB:flop:40bb:check_to_ip_single_raised_pot`

## New API

```http
GET /knowledge-base/branches
```

The response lists primary and active branches with:

- `branch_key`;
- `build_id`;
- `usage_status`;
- `planned_count`;
- `validated_count`;
- `ev_backed_count`;
- `is_primary`;
- `is_ready`.

## Real Answer

`RealAnswerResponse` now includes:

```json
{
  "branch_key": "BTN_vs_BB:flop:40bb:check_to_ip_single_raised_pot",
  "branch_build_id": "kb_8d27eeea8b004a30",
  "branch_usage_status": "active_branch"
}
```

For a primary answer, `branch_usage_status` is `primary`.

## Routing

Real Answer still starts from exact `spot_id` matching. This means:

- 30bb spots route to the 30bb primary branch;
- 40bb spots route to the 40bb active branch;
- 30bb and 40bb do not replace each other.

If several builds can answer the same exact spot:

1. primary branch first;
2. ready active branch second;
3. newer matching build after that.

## UI

The Knowledge Base panel now shows `Coverage branches`.

The Real Answer panel now shows:

- branch usage;
- branch key;
- branch build id.

## Current Local Branches

- primary: `kb_8bc973f2432b4239`
- active 40bb branch: `kb_8d27eeea8b004a30`

The 40bb branch remains active coverage, not primary.
