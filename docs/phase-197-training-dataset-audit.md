# Phase 197 - Training Dataset Audit

Goal: validate exact-solver training data and preserve an honest holdout before model work begins.

Implemented:

- Added `scripts/audit_solver_training_dataset.py`.
- Validates:
  - dataset schema;
  - required fields;
  - unique solution IDs.
- Reports:
  - row counts;
  - quality statuses;
  - street distribution;
  - effective-stack buckets;
  - action distribution.
- Writes deterministic 80/10/10 train, validation, and test JSONL files using a stable spot-ID hash.
- Added regression coverage.

Usage:

```powershell
python scripts/audit_solver_training_dataset.py
```
