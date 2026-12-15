# Phase 96 - Parser Regression Export

Goal: export runtime capture regression cases into repository fixtures that can run under pytest.

Implemented:

- Export endpoint:
  - `POST /capture/regression-cases/export`
- CLI script:
  - `scripts/export_capture_regression_cases.py`
- Fixture runner:
  - `apps/api/tests/test_capture_regression_fixtures.py`
- Default fixture directory:
  - `apps/api/tests/fixtures/capture_regression`
- Capture calibration UI button:
  - `Export fixtures`

Example CLI:

```powershell
python scripts/export_capture_regression_cases.py --tag ui --overwrite
```

Run exported fixtures:

```powershell
python -m pytest apps/api/tests/test_capture_regression_fixtures.py -q
```

Current limits:

- The export endpoint only writes inside the project root.
- The fixture runner focuses on parser/case shape validation first.
- Card image replay and advisor CI gates remain future work.
