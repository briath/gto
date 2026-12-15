# Phase 205: Shadow Holdout Protocol

Phase 205 reserves a future offline model-quality checkpoint that is separate
from routine model tuning.

## Why

The Phase 201-204 model metrics were inspected during development. They are
useful engineering signals, but they must not be treated as a final unbiased
quality estimate.

## Added

- Optional deterministic split protocol:
  - train: 75%;
  - validation: 10%;
  - test: 10%;
  - shadow: 5%.
- `shadow.jsonl` is reserved for a later milestone review.
- Existing 80/10/10 behavior remains the default for backward compatibility.

## Command

```powershell
python scripts/audit_solver_training_dataset.py `
  --with-shadow `
  --split-dir datasets/solver_training/shadow_splits `
  --manifest datasets/solver_training/shadow_audit.manifest.json
```

## Rule

Do not train on or repeatedly evaluate `shadow.jsonl`. Open it only after a
model version and acceptance thresholds have been frozen.
