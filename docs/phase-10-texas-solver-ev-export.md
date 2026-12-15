# Phase 10: TexasSolver EV Export

Phase 10 patches the local TexasSolver console fork so `dump_result` can emit per-action EV for each combo.

## Implemented

- Added read-only evaluation mode to `PCfrSolver`.
- Evaluation mode uses average strategy and does not update regrets.
- Added `PCfrSolver::dumpActionEvs`.
- Added `strategy.action_evs_bb` to action-node JSON output.
- Rebuilt the Docker-packaged `console_solver`.
- Verified the real solver smoke path returns:

```json
{
  "has_real_ev": true,
  "ev_source": "texas_solver_action_evs",
  "ev_unit": "bb"
}
```

## Output Shape

Action nodes now include both frequencies and EV:

```json
{
  "actions": ["CHECK", "BET 2.000000"],
  "strategy": {
    "actions": ["CHECK", "BET 2.000000"],
    "strategy": {
      "AsQs": [0.8, 0.2]
    },
    "action_evs_bb": {
      "AsQs": [0.12, 0.41]
    }
  }
}
```

## How EV Is Produced

The patch evaluates each child action with the trained average strategy. It divides each combo utility by the valid opponent reach mass so the output is per-combo action EV instead of a raw reach-weighted payoff.

## Current Scope

Supported now:

- Real TexasSolver EV export for the current HU flop smoke path.
- Python parser consumes `action_evs_bb`.
- Backend ranks recommendations by EV when available.
- UI shows `EV солвера`.

Still limited:

- Not validated against a commercial solver.
- Not yet a full arbitrary-node/postflop library.
- No ICM, bubble, ITM, final table, PKO EV.
- No preflop solver.
- No multiway solver.

## Build

Rebuild command:

```powershell
.\scripts\build_texas_solver.ps1
```

Smoke command:

```powershell
$env:PYTHONPATH='apps/api'
$env:REAL_SOLVER_ENABLED='true'
$env:REAL_SOLVER_KIND='texas_solver'
$runner=(Resolve-Path 'scripts/run_texas_solver_docker.ps1').Path
$resources=(Resolve-Path 'vendor_bin/texas_solver/resources').Path
$env:REAL_SOLVER_COMMAND="powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR=$resources
$env:REAL_SOLVER_INPUT_MODE='cli_args'
$env:REAL_SOLVER_TIMEOUT_SECONDS='300'
python -m app.solvers.smoke_texas_solver
```
