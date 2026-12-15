# Phase 92 - Realtime Tick History and Review

Goal: make realtime capture ticks inspectable and reviewable after they run.

Implemented:

- Every realtime tick is stored as a `capture_session_tick` knowledge-base event.
- Tick history API:
  - `GET /capture/ticks`
  - `GET /capture/sessions/{session_id}/ticks`
- Tick detail API:
  - `GET /capture/ticks/{source_ref}`
- Tick review API:
  - `POST /capture/ticks/{source_ref}/review`
- Review statuses:
  - `new`
  - `needs_region_fix`
  - `needs_template_fix`
  - `needs_parser_fix`
  - `needs_solution`
  - `accepted`
  - `ignored`
- Automatic review reasons for missing cards, OCR warnings, parser failures, and missing solutions.
- Capture calibration UI now includes recent tick history, filters, detail selection, and quick review buttons.

Recommended workflow:

1. Run `Проверить сейчас` several times.
2. Open recent tick history.
3. Select any weak tick.
4. Review missing fields, warnings, recognized cards, and best action.
5. Mark the tick as accepted, ignored, or as needing region/template/parser/solution work.

Current limits:

- Tick history is stored in the generic KB event log, not a dedicated high-volume table.
- History filters are in-memory over the latest event window.
- Corrected cards/situation are stored for review, but are not yet fed back into automatic retraining.
