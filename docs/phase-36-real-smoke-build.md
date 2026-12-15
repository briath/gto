# Phase 36: Real Solver Smoke Build

Phase 36 proves the real TexasSolver path end to end.

## Environment Used

```powershell
$env:PYTHONPATH = "apps/api"
$runner = (Resolve-Path "scripts/run_texas_solver_docker.ps1").Path
$resources = (Resolve-Path "vendor_bin/texas_solver/resources").Path
$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = "texas_solver"
$env:REAL_SOLVER_COMMAND = "powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR = $resources
$env:REAL_SOLVER_INPUT_MODE = "cli_args"
$env:REAL_SOLVER_TIMEOUT_SECONDS = "300"
```

`/solver/status` now reports:

- `real_solver_enabled=true`
- `solver_kind=texas_solver`
- `selected_adapter=texas_solver`
- `command_configured=true`
- `binary_found=true`
- `version=pokerbot TexasSolver Docker wrapper`

## Smoke Result

The direct smoke command works:

```powershell
python -m app.solvers.smoke_texas_solver
```

Observed result:

- `solver_kind=texas_solver`
- `real_solver=true`
- `has_real_frequencies=true`
- direct smoke sample returned `ev_source=texas_solver_action_evs`
- run artifacts were written under `solver_runs/texas_solver_*`

## KB Build Result

Created real KB build:

- `build_id=kb_fab686baf11f4a1c`
- `batch_id=2`
- `config_id=texas_solver_4324bf9ea7fe79bb`
- scope: `kb_btn_bb_srp_flop_30bb_v1`
- planned: `24`

Ran one item first, then a small chunk of three more.

Current result:

- solved: `4`
- failed: `0`
- queued: `20`
- solved percent: `16.67`
- solver kind distribution: `texas_solver: 4`, `unknown: 20`
- solver source distribution: `real: 24`
- quality distribution: `warning: 4`, `unknown: 20`

## Real Answer Verification

Verified a solved real spot through `/real-answer`:

- `status=ready`
- `source=library`
- `solver_kind=texas_solver`
- `is_real_solver=true`
- `is_demo_solver=false`
- recommendation returned successfully

## Important Finding

The direct smoke sample exposed real action EV, but the first generated KB nodes returned:

- `quality_status=warning`
- `ev_source=not_available`

This means the real solver execution path works, but the generated starter scope currently reaches nodes where EV extraction is not available or not emitted in the expected parser shape. Frequencies and recommendations still come through, but these solutions should remain marked as `warning` until EV availability is improved for generated KB nodes.

## Docker Note

Docker Desktop had to be started before the smoke run. Without Docker engine, the runner fails with:

```text
open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified
```

If Docker is running but the current shell lacks access, the runner can fail with:

```text
open //./pipe/dockerDesktopLinuxEngine: Access is denied
```

Run the smoke command from a shell with Docker pipe access.

## Phase 37 Follow-Up

Phase 37 found that the warning nodes were caused by generated hero hands outside the selected IP range profile. Range-aware generation is now implemented.

Use the newer build `kb_e24364c48ba9437d` for EV-backed real filling. The older `kb_fab686baf11f4a1c` should be kept only as a diagnostic artifact.

## Next Step

Continue the range-aware real build in small chunks and watch:

- `quality_status_distribution`;
- `ev_source`;
- failed count;
- solver run time per item.
