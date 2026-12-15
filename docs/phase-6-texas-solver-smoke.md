# Phase 6: TexasSolver Smoke Integration

Phase 6 turns the Phase 5 skeleton into a runnable real-solver adapter path.

## What Was Added

- Per-run solver directories under `solver_runs/`.
- TexasSolver command file generation as `commands.txt`.
- Console process execution with `-i <commands.txt> -r <resources> -m holdem`.
- `stdout.log`, `stderr.log`, and `result.json` capture for debugging.
- Parser handoff from `result.json` into the app's `DecisionAnalysis` shape.
- Smoke module: `python -m app.solvers.smoke_texas_solver`.
- Unit smoke test using a fake TexasSolver-compatible binary.
- Opt-in real integration test guarded by `RUN_REAL_SOLVER_TESTS=true`.

## Environment

```text
REAL_SOLVER_ENABLED=true
REAL_SOLVER_KIND=texas_solver
REAL_SOLVER_COMMAND=C:\path\to\TexasSolverConsole.exe
REAL_SOLVER_WORKDIR=C:\path\to\TexasSolver
REAL_SOLVER_RESOURCE_DIR=C:\path\to\TexasSolver\resources
REAL_SOLVER_INPUT_MODE=cli_args
REAL_SOLVER_OUTPUT_FILE=result.json
SOLVER_RUNS_DIR=solver_runs
REAL_SOLVER_TIMEOUT_SECONDS=120
```

`REAL_SOLVER_RESOURCE_DIR` can be omitted if `REAL_SOLVER_WORKDIR\resources` exists.

## Smoke Check

```powershell
$env:PYTHONPATH="apps/api"
python -m app.solvers.smoke_texas_solver
```

If no real binary is configured, the command exits cleanly and explains what is missing. If the binary is configured, it runs a small heads-up flop chipEV spot and prints the recommended action plus solver metadata.

## Current Boundary

The adapter now runs a real console-style process, but full production parsing still depends on the exact JSON schema emitted by the selected TexasSolver build. The current parser supports the app fixture schema and should be extended against a saved real `result.json` sample after the binary is available.
