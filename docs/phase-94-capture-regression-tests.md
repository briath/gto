# Phase 94 - Capture Regression Tests

Goal: turn corrected capture feedback into reusable regression cases.

Implemented:

- Create regression case from reviewed tick:
  - `POST /capture/ticks/{source_ref}/regression-case`
- List regression cases:
  - `GET /capture/regression-cases`
- Run one case:
  - `POST /capture/regression-cases/{case_id}/run`
- Batch run cases:
  - `POST /capture/regression-cases/run`
- Regression run reports are stored as `capture_regression_run` events.
- Capture calibration UI can create regression cases, run one case, and run all visible cases.

Case types:

- `parser_regression`
- `card_regression`
- `advisor_regression`
- `capture_quality_sample`

Current limits:

- Cases are stored in KB events, not a dedicated regression table.
- Card regression currently checks expected card data presence; future phases can replay image/template matching.
- Advisor regression depends on the current advisor/library/fallback behavior.
