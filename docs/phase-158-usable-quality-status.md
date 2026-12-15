# Phase 158 - Usable Quality Status

Goal: separate genuinely usable rows from perfectly clean rows.

Implemented:

- Mass fill status now reports:
  - `validated_count`;
  - `warning_quality_count`;
  - `usable_count`;
  - `ev_backed_count`;
  - `real_count`.
- CLI status prints usable/validated/warning-quality counts.

Meaning:

- `validated`: all quality checks passed.
- `warning`: real EV-backed solver output exists, but at least one diagnostic warning should be reviewed.
- `usable`: currently `validated + warning`, useful for tracking answer coverage while still keeping warnings visible.

Why this matters:

- A warning row can still answer a JSON spot better than fallback.
- For training and product confidence, warnings remain visible and should be reviewed before promoting a build as production-quality.
