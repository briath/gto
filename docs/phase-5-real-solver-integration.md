# Phase 5: Real Solver Integration Skeleton

Phase 5 prepares the app to switch from the fake solver to a real solver engine.

## Added Configuration

```text
REAL_SOLVER_ENABLED=false
REAL_SOLVER_KIND=texas_solver
REAL_SOLVER_COMMAND=
REAL_SOLVER_WORKDIR=
REAL_SOLVER_RESOURCE_DIR=
REAL_SOLVER_INPUT_MODE=cli_args
REAL_SOLVER_OUTPUT_FILE=result.json
SOLVER_RUNS_DIR=solver_runs
REAL_SOLVER_TIMEOUT_SECONDS=120
```

## Added Runtime Concepts

- Solver status endpoint.
- Solver adapter registry.
- TexasSolver adapter skeleton.
- TexasSolver command translator.
- TexasSolver parser fixture.
- `DecisionAnalysis.metadata` for solver provenance.

## Current Decision

TexasSolver is selected as the first real adapter target because its command-line tool accepts text commands and can dump JSON strategy results.

postflop-solver remains cloned for a future Rust adapter.

## Current Limitation

Phase 6 wires process execution, but the real TexasSolver binary is still an external dependency. Until `REAL_SOLVER_ENABLED=true` and `REAL_SOLVER_COMMAND` points to a working command, the app uses `fake_external_solver`.
