# Phase 200 - Weighted KNN Baseline

Goal: improve the transparent approximate benchmark without weakening the holdout gate.

Implemented:

- Upgraded the baseline from one nearest exemplar to inverse-distance weighted voting.
- Default neighbor count: 3.
- Recommended-action EV is averaged across winning-action neighbors.
- Evaluation records the neighbor count.
- The model remains offline-only unless it passes the unchanged Phase 199 gate.

Observed holdout improvement:

- best-action accuracy: `0.761905` -> `0.833333`;
- mean best-action EV absolute error: `0.521749bb` -> `0.399013bb`.

The improved baseline is still below the API-fallback thresholds and remains an offline benchmark.
