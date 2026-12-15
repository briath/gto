# Phase 150 - TexasSolver Runtime Setup

Phase 150 configures and verifies the first real Docker-backed TexasSolver runtime.

## Runtime

The project uses the Docker wrapper:

```powershell
scripts\run_texas_solver_docker.ps1
```

The exported Linux binary and resources are already present:

```text
vendor_bin/texas_solver/console_solver
vendor_bin/texas_solver/resources
```

The Docker image used by the wrapper:

```text
pokerbot-texas-solver-builder:latest
```

## Required Process Environment

Use absolute paths for the runner because TexasSolverAdapter executes from a per-run directory under `solver_runs`.

```powershell
$runner = (Resolve-Path 'scripts\run_texas_solver_docker.ps1').Path
$resources = (Resolve-Path 'vendor_bin\texas_solver\resources').Path
$env:REAL_SOLVER_ENABLED = 'true'
$env:REAL_SOLVER_KIND = 'texas_solver'
$env:REAL_SOLVER_COMMAND = "powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR = $resources
$env:REAL_SOLVER_INPUT_MODE = 'cli_args'
$env:REAL_SOLVER_TIMEOUT_SECONDS = '300'
```

## Verification

Runtime status:

```powershell
python scripts/check_real_solver_runtime.py
```

Verified result:

```json
{
  "status": "ready",
  "selected_adapter": "TexasSolverAdapter",
  "will_use_real_solver": true,
  "binary_found": true
}
```

## First Strict Real Seed Solve

Create or reuse the seed build:

```powershell
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver --limit 1
```

Run one strict real item:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real --retry-failed
```

Verified result:

```json
{
  "build_id": "kb_seed_181bb08426f0c65a",
  "config_id": "texas_solver_9cf0927b5f8bc167",
  "done_count": 1,
  "failed_count": 0
}
```

The stored solution is:

```text
bb_vs_btn_flop_as7d2c_ahkh_20bb_bet_e1d517b6__texas_solver_9cf0927b5f8bc167
```

with:

```text
status=done
quality_status=validated
ev_source=texas_solver_action_evs
```

## JSON Answer Smoke

Added exact real-seed example:

```text
examples/decision_json/btn_vs_bb_flop_real_seed_20bb.json
```

Command:

```powershell
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_real_seed_20bb.json
```

Verified answer:

```text
status=ready
source=library
solver_kind=texas_solver
is_real_solver=true
quality_status=validated
ev_source=texas_solver_action_evs
best_action=Bet 73% pot
```

## Notes

- Docker Desktop must be running and accessible to the process that launches the solver.
- The relative runner path failed because the solver process runs from `solver_runs/<run_id>`.
- Use `--retry-failed` after fixing runtime configuration for a previously failed batch item.
