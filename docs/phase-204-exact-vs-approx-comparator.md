# Phase 204: Exact vs Approximate Comparator

Phase 204 adds an offline quality-inspection layer for the experimental MLP model.

## Why

The approximate model is useful only when its limits are visible. It must not be
presented as an exact GTO answer. TexasSolver records remain authoritative.

## Added

- `scripts/compare_exact_approx_json.py`: compares one JSON situation with its
  stored TexasSolver answer.
- `scripts/compare_approx_model_dataset.py`: builds an aggregate report for a
  JSONL dataset.
- Action match, EV delta, absolute EV error, action distributions, and
  stack-bucket metrics.
- Strict reuse of the Phase 203 offline-only scope guard.

## Commands

```powershell
python scripts/compare_exact_approx_json.py examples/decision_json/ready_kb/EXAMPLE.json
python scripts/compare_approx_model_dataset.py
```

The aggregate report is written to:

```text
reports/approx_mlp_exact_comparison.json
```

## Boundary

This is an offline study experiment. It does not enable live poker assistance
and it does not replace exact TexasSolver solutions.
