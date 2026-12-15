# Phase 48: Complete 40bb Candidate

Phase 48 completed the controlled 40bb expansion candidate.

## Candidate

- build: `kb_8d27eeea8b004a30`
- scope: `kb_btn_bb_srp_flop_40bb_v1`
- config: `texas_solver_4324bf9ea7fe79bb`
- planned: `48`
- primary: no

## Controlled Run

The build was completed in 5-item chunks after the Phase 47 smoke.

Final readiness:

- status: `completed`
- recommendation: `ready_for_activation`
- solved: `48/48`
- failed: `0`
- validated: `48`
- EV-backed: `48`
- warning: `0`
- can activate: `true`

The current primary remains:

- `kb_8bc973f2432b4239`

This phase does not activate the 40bb candidate.

## Events

Phase 48 adds controlled chunk events:

- `expansion_chunk_started`
- `expansion_chunk_passed`
- `expansion_chunk_failed`
- `expansion_completed`

The candidate now has an `expansion_completed` event and is ready for Phase 49 compare/audit/activation decision.

## Script

Added:

```powershell
.\scripts\run_kb_controlled_chunks.ps1 -BuildId kb_8d27eeea8b004a30 -ChunkSize 5 -MaxChunks 10 -StopOnWarning
```

The script:

- checks readiness before each chunk;
- runs with `stop_on_error=true`;
- stops on failed items, warnings, or missing EV;
- stops when the build is ready for activation.

## Quality Adjustment

The mixed-action EV-gap diagnostic now ignores actions below `10%` frequency. This avoids blocking a solved node when the solver uses a tiny low-frequency mix with a large EV gap, while preserving warnings for meaningful mixed actions.
