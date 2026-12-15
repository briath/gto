# Phase 149 - Real Solver Runtime Gate

Phase 149 blocks accidental fake fallback when a seed build is meant to run through a real solver.

## Goal

Before running real seed batches, prove that the runtime will actually use `TexasSolverAdapter`.

## Runtime Status

CLI:

```powershell
python scripts/check_real_solver_runtime.py
```

API:

```http
GET /solver/runtime-status
```

The response includes:

- `status`;
- `real_solver_enabled`;
- `solver_kind`;
- `real_solver_command`;
- `binary_found`;
- `selected_adapter`;
- `will_use_real_solver`;
- `fallback_reason`;
- `timeout_seconds`.

## Strict Real Seed Run

Use strict mode before writing real seed solutions:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real
```

Or with an existing config:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --config-id <real_config_id> --run-items 1 --strict-real
```

If runtime status says the app would use fake fallback, strict mode stops before batch solve runs.

## Required Environment

```powershell
$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = "texas_solver"
$env:REAL_SOLVER_COMMAND = "<path-to-runner-or-binary>"
```

`REAL_SOLVER_COMMAND` must point to an executable command that the process can find.

## Quality Check

After strict real run, the result is checked for:

- `quality_status=validated`;
- `ev_source=texas_solver_action_evs`.

If a done solution fails those checks, the seed run reports errors instead of silently treating it as real GTO data.

## Safe Flow

```powershell
python scripts/check_real_solver_runtime.py
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver --limit 1
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_ready.json
```

Only continue to larger chunks after the first strict run produces validated EV-backed solutions.
