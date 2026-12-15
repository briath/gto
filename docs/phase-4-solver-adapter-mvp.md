# Phase 4: Solver Adapter MVP

Phase 4 adds a production-shaped solver execution path using a fake external solver process.

## Current Solver MVP Scope

- NLHE only.
- Heads-up only.
- Flop only.
- chipEV only.
- No ICM, ITM, bubble, bounty, or final-table logic.
- Default placeholder IP/OOP ranges.
- Simplified bet tree.

## New Endpoints

```text
POST /solver/capability
POST /solve-jobs/{job_id}/run
```

## Execution Flow

1. UI checks `/solver/capability`.
2. User creates a solve job.
3. User runs the solve job.
4. `ExternalSolverAdapter` builds `SolverInput`.
5. Adapter calls `apps/api/solver_bins/fake_solver.py` as an external process.
6. Raw JSON output is parsed into `DecisionAnalysis source="solver"`.
7. Solver analysis overwrites mock cache for the same normalized spot.
8. Next `Analyze` returns `source="cache"` with solver-backed explanation.

## Replacing Fake Solver Later

The fake process can be replaced by setting:

```powershell
$env:SOLVER_COMMAND="path-to-real-solver --some --args"
$env:SOLVER_TIMEOUT_SECONDS="60"
```

The real command must accept an input JSON file path as the final argument and write JSON to stdout, or the adapter should be specialized for that solver.

