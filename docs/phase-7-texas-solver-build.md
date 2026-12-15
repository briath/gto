# Phase 7: TexasSolver Docker Build

Phase 7 gets a real TexasSolver `console_solver` build running from this project.

## Build Strategy

The default `TexasSolver` clone on `master` is GUI-oriented and does not include the CMake console build. The upstream `console` branch is cloned separately:

```text
third_party/solvers/TexasSolver-console
```

That branch contains:

- `CMakeLists.txt`
- `console_solver` target
- `resources`
- sample command files

## Build Command

```powershell
.\scripts\build_texas_solver.ps1
```

The script builds Docker image `pokerbot-texas-solver-builder` and exports:

```text
vendor_bin/texas_solver/console_solver
vendor_bin/texas_solver/resources
```

The Linux binary is not run directly on Windows. Use the wrapper:

```powershell
scripts/run_texas_solver_docker.ps1
```

## Runtime Environment

```powershell
$env:PYTHONPATH="apps/api"
$env:REAL_SOLVER_ENABLED="true"
$env:REAL_SOLVER_KIND="texas_solver"
$runner=(Resolve-Path "scripts/run_texas_solver_docker.ps1").Path
$resources=(Resolve-Path "vendor_bin/texas_solver/resources").Path
$env:REAL_SOLVER_COMMAND="powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR=$resources
$env:REAL_SOLVER_INPUT_MODE="cli_args"
$env:REAL_SOLVER_TIMEOUT_SECONDS="300"
python -m app.solvers.smoke_texas_solver
```

## Build Findings

- Docker Desktop must be running.
- The Dockerfile needs `python3`, `python3-dev`, and `python3-distutils` because the bundled old `pybind11` CMake scripts require Python/distutils.
- `commands.txt` must be written with LF line endings. TexasSolver does not trim CR on no-argument commands like `build_tree`.
- TexasSolver does not accept placeholder ranges like `22+`; the adapter now uses explicit sample-compatible ranges.

## Current Parser Boundary

The real output root has this shape:

```json
{
  "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
  "strategy": {
    "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
    "strategy": {
      "AsQs": [0.7728, 0.225, 0.0022]
    }
  }
}
```

The MVP parser extracts root action frequencies for the hero combo. EV extraction and tree-node traversal are future work.
