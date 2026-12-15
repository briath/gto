# Phase 206: Shadow-Reserved MLP v2

Phase 206 trains a new offline MLP artifact without touching the reserved
shadow split.

## Inputs

- Exact validated TexasSolver snapshot: 2603 rows.
- Train split: 1972 rows.
- Validation split: 261 rows.
- Test split: 248 rows.
- Reserved shadow split: 122 rows.

## Artifact

```text
models/approx_mlp/btn_vs_bb_flop_shadow_reserved_v2.joblib
```

## Test Metrics

- Best-action accuracy: `0.923387`.
- Mean best-EV absolute error: `0.142254 bb`.
- Maximum best-EV absolute error: `2.638775 bb`.

The test gate passes for a guarded offline experiment. The model is not wired
into the exact-library API and the shadow split has not been evaluated.

## Known Limitation

scikit-learn reported that optimization had not converged after 400
iterations. A later training pass should address convergence before any
broader use is considered.
