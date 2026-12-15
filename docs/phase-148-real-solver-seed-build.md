# Phase 148 - Real Solver Seed Build

Phase 148 makes seed builds configurable for real solver-backed database filling.

## Goal

Use the reproducible seed pack through the normal KB build pipeline while explicitly choosing the solver config:

```text
seed config -> spot pack -> batch solve -> KB build -> solution records -> JSON answer
```

## New CLI Options

Create a seed build with an explicit solver kind:

```powershell
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver
```

Create a seed build against an existing solver config:

```powershell
python scripts/seed_kb_mvp.py --mode build --config-id <config_id>
```

Run a bounded real-solver smoke chunk:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --config-id <config_id> --run-items 1
```

The same parameters are available through:

```http
POST /knowledge-base/seed/build
```

```json
{
  "mode": "run-build",
  "config_id": "texas_solver_...",
  "run_items": 1
}
```

## Real Solver Requirement

`--solver-kind texas_solver` creates a TexasSolver-flavored config row, but actual real solving still depends on the runtime environment:

```powershell
$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = "texas_solver"
$env:REAL_SOLVER_COMMAND = "<path-to-runner-or-binary>"
```

If the binary is not found or real solver mode is disabled, the shared solver registry falls back to the fake external solver. Treat that as demo data.

## Recommended Fill Order

1. Create or choose a real config.
2. Create a seed build with `--config-id`.
3. Run one item with `--run-items 1`.
4. Check `/knowledge-base/seed/inventory`.
5. Check `/decision/from-json` on a matching JSON file.
6. Continue with small chunks only if quality is validated and EV-backed.

## Quality Rules

- Real usable answers should come from `solver_kind=texas_solver`.
- Real usable answers should have `ev_source=texas_solver_action_evs`.
- Real usable answers should have `quality_status=validated`.
- Demo/fake solutions must not be treated as GTO.
- Prefer build/run-build over direct solve for anything beyond local smoke checks.

## Verification

```powershell
python -m pytest apps/api/tests/test_phase146_kb_seed_pack.py -q
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver --limit 1
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1
```

The first command verifies the code path. The last two verify local runtime behavior; real solver quality depends on the environment variables and binary availability.

Phase 149 adds the runtime gate:

```powershell
python scripts/check_real_solver_runtime.py
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real
```

Use `--strict-real` for any run that should write real solver data.
