# Phase 199 - Approximate Model Quality Gate

Goal: prevent an insufficiently accurate approximate model from silently becoming an API answer source.

Implemented:

- Added `scripts/check_approx_model_quality.py`.
- Default API-experiment thresholds:
  - best-action accuracy >= 0.85;
  - mean best-action EV absolute error <= 0.35bb.
- Writes an auditable JSON report.
- Returns a failing exit code when the model must remain offline only.
- Added regression coverage.

Current baseline result:

- best-action accuracy: `0.761905`;
- mean best-action EV absolute error: `0.521749bb`;
- decision: keep offline only and improve the model.

Exact TexasSolver lookup remains the application answer source.
