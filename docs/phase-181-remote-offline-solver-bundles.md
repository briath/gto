# Phase 181 - Remote Offline Solver Bundles

Goal: solve independent KB spots on Colab or a cloud VM without exposing the local PostgreSQL database.

Implemented:

- Added a versioned file protocol:
  - `pokerbot.remote-solver-bundle.v1`;
  - `pokerbot.remote-solver-result.v1`.
- Added local export that reserves queued batch items before handing them to another machine.
- Added standalone offline solving with the configured TexasSolver adapter.
- Added local idempotent result import:
  - validates batch, config, item, spot, and solution identities;
  - saves solver analysis;
  - recalculates quality metadata;
  - completes or fails the reserved batch items;
  - safely skips already imported results.
- Added an integration test for `export -> solve -> import -> import again`.

Local export:

```powershell
python scripts/export_remote_solver_bundle.py --batch-id 123 --max-items 100 --output remote_io/bundle.json
```

Remote solve:

```bash
python scripts/solve_remote_solver_bundle.py --input remote_io/bundle.json --output remote_io/result.json
```

Local import:

```powershell
python scripts/import_remote_solver_results.py --input remote_io/result.json
```
