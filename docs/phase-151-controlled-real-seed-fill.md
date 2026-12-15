# Phase 151 - Controlled Real Seed Fill

## Goal

Start filling the MVP solution base with real TexasSolver-backed seed spots in small, auditable chunks.

This phase is intentionally controlled: first verify runtime, then create a full seed build, then solve a small number of queued spots, then inspect inventory before continuing.

## What Was Added

- Seed CLI inventory mode:

```powershell
python scripts/seed_kb_mvp.py --mode inventory
```

- Inventory metadata for seed builds:
  - build id;
  - pack id;
  - batch id;
  - config id;
  - solver kind;
  - planned, queued, done, failed, skipped counts;
  - validated solution count;
  - EV-backed solution count;
  - real/demo solution count;
  - failed solution samples.

- Tests for inventory mode and CLI output.

## Real Runtime Setup Used

Use absolute paths because the solver process runs from a per-run folder under `solver_runs`.

```powershell
$runner=(Resolve-Path 'scripts\run_texas_solver_docker.ps1').Path
$resources=(Resolve-Path 'vendor_bin\texas_solver\resources').Path
$env:REAL_SOLVER_ENABLED='true'
$env:REAL_SOLVER_KIND='texas_solver'
$env:REAL_SOLVER_COMMAND="powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR=$resources
$env:REAL_SOLVER_INPUT_MODE='cli_args'
$env:REAL_SOLVER_TIMEOUT_SECONDS='300'
```

## Commands

Check the real solver runtime:

```powershell
python scripts/check_real_solver_runtime.py
```

Create the full seed build:

```powershell
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver
```

Inspect seed inventory:

```powershell
python scripts/seed_kb_mvp.py --mode inventory
```

Run a small strict-real chunk:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --run-items 3 --strict-real --retry-failed
```

Check the same JSON answer path used by the product flow:

```powershell
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_real_seed_20bb.json
```

## Result

Runtime status:

- `status=ready`
- `selected_adapter=TexasSolverAdapter`
- `will_use_real_solver=true`
- `input_mode=cli_args`

Seed build:

- build id: `kb_seed_5f19da26ef4fb334`
- pack id: `pack_93905f8275b79b4c0b572e4b`
- batch id: `2`
- config id: `texas_solver_9cf0927b5f8bc167`
- solver kind: `texas_solver`
- planned count: `80`

First real chunk:

- solved count: `3`
- batch done count: `3`
- batch queued count: `77`
- failed count: `0`

Inventory for the real build:

- validated count: `3`
- EV-backed count: `3`
- real count: `3`
- demo count: `0`
- failed solution count: `0`

JSON answer smoke:

- `status=ready`
- `source=library`
- `is_real_solver=true`
- `quality_status=validated`
- `ev_source=texas_solver_action_evs`
- best action for the 20bb smoke spot: `Bet 73% pot`

## Continue Filling

Continue in chunks, checking inventory after every run:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --run-items 5 --strict-real --retry-failed
python scripts/seed_kb_mvp.py --mode inventory
```

Increase `--run-items` only after several clean chunks. Keep `--strict-real` enabled for production-quality base filling.

For the first larger generated pack, use:

```powershell
python scripts/seed_kb_mvp.py --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --mode build --solver-kind texas_solver
.\scripts\run_mass_seed_fill.ps1 -Config config\kb_seed\btn_vs_bb_flop_mass_1000.json -RunItems 100 -Chunks 10
```

This pack generates 1000 BTN vs BB flop spots:

- 50 generated unpaired flop boards;
- 4 hero hands per board, filtered through the default solver IP range;
- 5 stack depths: 20bb, 30bb, 38bb, 40bb, 60bb.

The long worker logs to `reports/mass_seed_fill.log` and records seed inventory after every chunk.

## Success Criteria

A chunk is acceptable only when:

- `failed_count=0`;
- solved items have `quality_status=validated`;
- solved items have `ev_source=texas_solver_action_evs`;
- solved items are counted as real, not demo;
- `/decision/from-json` or `scripts/answer_from_json.py` returns `ready / library` for an exact solved spot.

## Still Not Supported

- Automatic full 80-spot background scheduler.
- Automatic Docker Desktop startup without operator permission.
- Automatic cleanup of old fake/test seed builds.
- ICM, bubble, ITM, final table, and multiway seed fills.
