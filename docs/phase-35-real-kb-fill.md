# Phase 35: Real Knowledge Base Fill

Phase 35 makes solution-base filling safer and more honest.

## Implemented

- `spot_id` is hero-hand specific, so different hero cards on the same board no longer share one solution key.
- Real Answer responses expose solver provenance:
  - `solver_kind`;
  - `is_real_solver`;
  - `is_demo_solver`;
  - `quality_status`;
  - `ev_source`.
- Solution detail and solution-library search rows expose the same solver provenance fields.
- Exact Real Answer lookup prefers a real solver solution over a demo/fake solution when both exist for the same spot and settings.
- Similar matching tie-breaks toward non-demo solver results.
- Knowledge-base coverage includes:
  - `solver_kind_distribution`;
  - `solver_source_distribution`.
- Repeatable PowerShell scripts were added:
  - `scripts/create_kb_build.ps1`;
  - `scripts/run_kb_build.ps1`.

## Why

The app can now fill a database without mixing demo output and real solver output silently. A user can see whether a recommendation came from a real solver or from a fake/demo pipeline.

## First Real Fill Flow

1. Configure the real solver environment:

```powershell
$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = "texas_solver"
$env:REAL_SOLVER_COMMAND = ".\scripts\run_texas_solver.ps1"
```

2. Start the API.

3. Create a KB build:

```powershell
.\scripts\create_kb_build.ps1 -ScopeId kb_btn_bb_srp_flop_30bb_v1 -ConfigId <real_config_id>
```

4. Run one item first:

```powershell
.\scripts\run_kb_build.ps1 -BuildId <build_id> -MaxItems 1 -StopOnError
```

5. If quality and Real Answer lookup are correct, continue in chunks:

```powershell
.\scripts\run_kb_build.ps1 -BuildId <build_id> -MaxItems 5
```

## Success Criteria

- Starter scope has unique `spot_id` values for every generated hero hand.
- `solution_records` count matches solved unique spots.
- `/real-answer` returns `source=library`.
- `/real-answer` includes `is_real_solver=true` for real solver answers.
- Demo/fake answers are visibly marked as demo.

## Still Not Done

- Automatic real solver config creation from current `.env`.
- Background long-running KB scheduler.
- Deleting or archiving old demo builds.
- Large-scale real solver benchmark coverage.
