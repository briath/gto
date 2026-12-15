# Phase 196 - Solver Training Dataset Export

Goal: turn the growing exact-solution library into a reproducible dataset for a future approximate model.

Implemented:

- Added `scripts/export_solver_training_dataset.py`.
- Exports versioned JSONL rows from PostgreSQL.
- Includes only done TexasSolver EV-backed solutions.
- Defaults to fully validated solutions.
- Optional `--include-warning` keeps reviewable warning rows for experiments.
- Each row includes:
  - normalized situation input;
  - solver config and provenance;
  - recommended action;
  - EV and frequency evaluations for every returned action;
  - derived metrics.
- Writes a JSON manifest with row and quality counts.
- Added regression coverage.

Export the strict dataset:

```powershell
python scripts/export_solver_training_dataset.py
```

Exact library lookup remains authoritative. A future learned model is intended for approximate suggestions when an exact solution is absent.
