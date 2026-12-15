# Phase 47: Controlled 40bb Expansion Smoke

Phase 47 starts the first roadmap expansion recommended by Phase 46.

## Selected Scope

The planner selected:

- scope: `kb_btn_bb_srp_flop_40bb_v1`;
- name: `BTN vs BB SRP flop 40bb`;
- planned spots: `48`;
- risk: `low`;
- reason: same BTN vs BB flop family as the current primary, with a new common tournament stack depth.

## Local Build

Created candidate:

- build: `kb_8d27eeea8b004a30`;
- pack: `pack_f17da1a8ddaded1e5abcade0`;
- config: `texas_solver_4324bf9ea7fe79bb`;
- planned: `48`;
- primary: no.

This build is a candidate only. It does not affect Real Answer primary selection.

## Smoke Result

The first sandboxed run failed because the process could not access the Docker pipe:

```text
open //./pipe/dockerDesktopLinuxEngine: Access is denied
```

The run was retried with Docker access and passed:

- solved: `3/48`;
- failed: `0`;
- validated: `3`;
- EV-backed: `3`;
- queued remaining: `45`;
- readiness: `continue`;
- can_continue: `true`;
- can_activate: `false`.

Recorded events:

- `expansion_smoke_started`;
- `expansion_smoke_failed` for the sandbox/Docker permission failure;
- `expansion_smoke_started`;
- `expansion_smoke_passed` for the real retry.

## Next Step

Continue in controlled chunks:

```json
{
  "max_items": 5,
  "retry_failed": false,
  "stop_on_error": true
}
```

After each chunk, check:

```http
GET /knowledge-base/builds/kb_8d27eeea8b004a30/readiness
GET /knowledge-base/inventory
```

Stop immediately if:

- `failed_count > 0`;
- `warning_count > 0`;
- `ev_backed_count < completed_count`;
- readiness becomes `pause_and_debug`.
