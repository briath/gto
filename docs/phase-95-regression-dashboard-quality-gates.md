# Phase 95 - Regression Dashboard and Quality Gates

Goal: make capture regression cases useful as a quality control layer.

Implemented:

- Regression inventory endpoint:
  - `GET /capture/regression-inventory`
- Quality gate endpoint:
  - `GET /capture/regression-quality-gate`
- Regression failure summary:
  - `GET /capture/regression-failures`
- Gate checks for parser/card/advisor coverage, recent runs, pass rate, and unrun cases.
- Capture calibration UI dashboard with total cases, pass rate, gate status, case type counts, failed cases, and refresh/run controls.

Current default gate settings:

- `min_parser_cases`: 1
- `min_card_cases`: 0
- `min_advisor_cases`: 0
- `min_pass_rate`: 0.8
- `max_unrun_cases`: 5
- `stale_after_days`: 30

Workflow:

1. Create regression cases from corrected ticks.
2. Run one case or batch run all cases.
3. Open inventory/gate status.
4. Review failed cases and suggested fixes.
5. Fix parser/templates/advisor coverage before risky capture pipeline changes.

Current limits:

- Gate settings are code defaults, not editable in UI yet.
- Recent run logic uses latest stored run per case from KB events.
- Failure suggestions are rule-based by case type.
