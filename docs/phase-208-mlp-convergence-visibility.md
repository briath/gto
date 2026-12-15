# Phase 208: MLP Convergence Visibility

Phase 208 records optimizer convergence details for newly trained offline MLP
artifacts and runs a converged v3 experiment.

## Added

New training summaries expose:

- configured maximum iterations;
- classifier iterations;
- EV-regressor iterations;
- combined convergence flag.

## v3 Experiment

Artifact:

```text
models/approx_mlp/btn_vs_bb_flop_shadow_reserved_v3.joblib
```

Training completed cleanly:

- classifier iterations: `651 / 1200`;
- EV-regressor iterations: `257 / 1200`;
- converged: `true`.

Ordinary test metrics:

- best-action accuracy: `0.907258`;
- mean best-EV absolute error: `0.142254 bb`.

v3 converges cleanly but has lower ordinary test action accuracy than v2. Both
remain offline experiments. The reserved shadow split remains unopened.
