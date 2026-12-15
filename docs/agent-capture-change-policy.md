# Agent Capture Change Policy

These rules are for future coding agents working on the capture/realtime pipeline.

## Risky Files

Treat changes to these files as capture-risky:

- `apps/api/app/core/situation_parser.py`
- `apps/api/app/core/card_recognition.py`
- `apps/api/app/core/capture_calibration.py`
- `apps/api/app/core/capture_sessions.py`
- `apps/api/app/models/schemas.py`
- `apps/web/src/pages/CaptureCalibrationPage.tsx`
- `apps/web/src/api/client.ts`
- `apps/web/src/api/types.ts`

## Before Risky Changes

- Read `docs/phase-97-ci-quality-gate.md`.
- Run `python scripts/run_capture_quality_gate.py --skip-api`.
- Check existing regression failures if the API is running.

## After Risky Changes

- Run relevant focused tests.
- Run `python scripts/run_capture_quality_gate.py --skip-api`.
- Run frontend build when web/API contracts changed.
- Do not ignore failed exported fixtures.
- If a runtime case was fixed, create a regression case and export it.

## Review Discipline

- Parser fixes should add or update parser regression coverage.
- Card recognition fixes should add card/template regression coverage when possible.
- Capture/OCR fixes should preserve old reviewed examples unless the old expected behavior was wrong.
