# Pre-Change Capture Quality Checklist

Use this before changing parser, OCR, card recognition, capture sessions, or capture schemas.

## Quick Gate

Run:

```powershell
.\scripts\quality_capture.ps1 quick
```

This checks exported capture regression fixtures without requiring the API server.

## Parser Changes

- Export latest useful cases when the API is running.
- Run `python scripts/run_capture_quality_gate.py --skip-api`.
- Run parser-related API tests.
- If a parser regression fails, fix it before continuing.
- If a runtime review fixed a parser gap, create/export a regression fixture.

## Card Recognition Changes

- Run card recognition/template tests.
- Run capture regression fixtures.
- Add card regression cases for known template/region failures.

## OCR And Capture Changes

- Run capture calibration/session tests.
- Run the capture quality gate.
- Re-check failed or warning capture ticks in the UI.

## After Changes

- Replay failed cases.
- Update or create feedback tasks.
- Create regression cases for fixed bugs.
- Export fixtures when the case should become part of the repository corpus.
