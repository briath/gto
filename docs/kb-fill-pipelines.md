# Knowledge Base Fill Pipelines

This project now has several ways to fill the solution library. Use this file to choose the right one.

## Recommended Production Path

Use build-based flows:

```text
scope or seed config
-> generated spots
-> spot pack
-> batch solve
-> knowledge base build
-> solution records
-> /decision/from-json or /decision/recommend
```

This path keeps coverage, batch status, solver provenance, and future activation/audit tools connected.

## Pipeline Types

### Seed Build Mode

Command:

```powershell
python scripts/seed_kb_mvp.py --mode build
python scripts/seed_kb_mvp.py --mode run-build --run-items 5
```

API:

```http
POST /knowledge-base/seed/build
```

Use this for reproducible seed packs that should become normal KB builds. It creates:

- `spot_definitions`;
- `spot_packs`;
- `batch_solve_jobs`;
- `knowledge_base_builds`;
- `solution_records` only after the batch runner solves items.

### Normal KB Build Mode

Commands:

```powershell
.\scripts\create_kb_build.ps1 -ScopeId kb_btn_bb_srp_flop_30bb_v1 -ConfigId <config_id>
.\scripts\run_kb_build.ps1 -BuildId <build_id> -MaxItems 5
```

Use this for predefined KB scopes and branch expansions.

### MVP Coverage Mode

API:

```http
POST /mvp/coverage/create-missing-batch
```

Use this when MVP coverage reports missing cells and you want to generate only missing coverage.

### Direct Seed Solve Mode

Command:

```powershell
python scripts/seed_kb_mvp.py --mode solve
```

This writes demo/fake `solution_records` directly. Keep it for local smoke checks only. It bypasses `spot_pack`, `batch_solve_job`, and `knowledge_base_build`.

## Rule

For anything that should behave like a real GTO Wizard-style answer base, prefer `build` or `run-build`. Direct `solve` is only a shortcut for proving the JSON advice path works.
