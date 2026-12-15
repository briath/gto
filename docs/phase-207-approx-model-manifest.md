# Phase 207: Approximate Model Manifest

Phase 207 makes offline approximate-model artifacts reproducible.

## Added

- `scripts/create_approx_model_manifest.py`.
- SHA-256 fingerprints for:
  - model artifact;
  - exact TexasSolver dataset snapshot;
  - train, validation, test, and reserved shadow splits;
  - selected evaluation reports.
- Row counts for JSONL inputs.
- Explicit `shadow_policy.evaluated=false` marker.

## Command

```powershell
python scripts/create_approx_model_manifest.py `
  --report reports/approx_mlp_shadow_reserved_v2_test_evaluation.json `
  --report reports/approx_mlp_shadow_reserved_v2_exact_comparison.json `
  --report reports/approx_mlp_shadow_reserved_v2_quality_gate.json
```

The manifest is written beside the v2 MLP model artifact.
