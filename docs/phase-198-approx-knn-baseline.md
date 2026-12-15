# Phase 198 - Approximate KNN Baseline

Goal: establish a transparent approximate-model baseline before neural-network experiments.

Implemented:

- Added a compact weighted nearest-neighbor model trained from the validated JSONL train split.
- The current baseline uses weighted voting across the nearest 3 exemplars.
- Features include:
  - effective stack;
  - pot and current bet;
  - board and hero ranks;
  - suit texture;
  - hero-board rank overlap.
- Added:
  - `scripts/train_approx_knn_model.py`;
  - `scripts/evaluate_approx_knn_model.py`.
- Evaluation reports:
  - best-action accuracy;
  - mean neighbor distance;
  - mean absolute best-action EV error.
- Added regression coverage.

This model is an experimental benchmark only. Exact TexasSolver library answers remain authoritative. It must not be presented as GTO advice until holdout quality and scope gates are strong enough.
