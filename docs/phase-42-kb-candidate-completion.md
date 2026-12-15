# Phase 42: KB Candidate Completion

Phase 42 completed the Phase 41 expansion candidate without changing the primary active build.

## Target Build

- Build ID: `kb_8bc973f2432b4239`
- Scope: `kb_btn_bb_srp_flop_30bb_expansion_v1`
- Config: `texas_solver_4324bf9ea7fe79bb`
- Goal: finish the remaining BTN vs BB SRP flop 30bb expansion spots.

## Readiness Improvements

`GET /knowledge-base/builds/{build_id}/readiness` now includes:

- `next_action`
- `can_continue`
- `can_activate`
- `blocking_reasons`
- `completed_count`
- `validated_count`
- `ev_backed_count`
- `unknown_count`
- `warning_count`
- `failed_item_count`

For expansion builds, completion uses `solved + skipped == planned`. This matters because skipped spots are already solved exact active-library solutions.

## Helper Script

Added:

```powershell
.\scripts\run_kb_candidate_until_pause.ps1 -BuildId kb_8bc973f2432b4239 -MaxItemsPerChunk 5 -MaxChunks 10 -StopOnError
```

The script:

- reads readiness;
- runs a chunk only when `can_continue=true`;
- checks readiness after every chunk;
- stops at `pause_and_debug`, `archive_candidate`, or `ready_for_activation`.

## Run Result

The candidate was continued in chunks of 5 with real TexasSolver.

Final readiness:

- recommendation: `ready_for_activation`
- can_continue: `false`
- can_activate: `true`
- planned: `54`
- solved new: `30`
- skipped existing active: `24`
- completed: `54`
- failed: `0`
- queued: `0`
- remaining: `0`
- validated: `54`
- EV-backed: `54`
- unknown: `0`
- warnings: `0`
- EV source: `texas_solver_action_evs: 54`

## Real Answer Verification

Three new expansion spots were checked through `/real-answer`.

All returned:

- `status=ready`
- `source=library`
- `solver_kind=texas_solver`
- `quality_status=validated`
- `ev_source=texas_solver_action_evs`

## Primary Build

The primary active build remains unchanged:

- `kb_e24364c48ba9437d`

Phase 43 later activated this candidate as the explicit primary build.
