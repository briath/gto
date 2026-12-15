# Phase 201 - Sklearn MLP Experiment

Goal: compare a reproducible neural-network experiment against the transparent weighted-KNN baseline.

Implemented:

- Added an offline `scikit-learn` MLP experiment:
  - classifier for the best action;
  - regressor for best-action EV.
- Added:
  - `scripts/train_approx_mlp_model.py`;
  - `scripts/evaluate_approx_mlp_model.py`;
  - `apps/api/requirements-model.txt`.
- Uses the same audited train and test splits as the KNN benchmark.
- Saves a reproducible Joblib artifact with fixed random state.
- Added regression coverage.

This experiment remains offline-only. It cannot become an API fallback without passing the unchanged holdout gate.
