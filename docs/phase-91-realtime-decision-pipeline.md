# Phase 91 - Realtime Decision Pipeline v1

Goal: connect realtime capture ticks to the parser and decision advisor.

Implemented:

- Each capture tick now builds decision metadata, not only raw OCR/card output.
- Tick text is parsed through the situation parser using capture config defaults.
- Valid parsed situations can be sent to the decision advisor.
- Tick results include `decision_status`, `parse_result`, `situation`, `advisor_response`, and `missing_fields`.
- Manual tick endpoint: `POST /capture/sessions/{session_id}/tick`.
- Capture calibration UI can run `Проверить сейчас` and show best action, missing fields, parse confidence, and warnings.

Decision statuses:

- `captured`: raw capture state before parsing.
- `parsed`: parser produced a valid situation, but no advisor callback was used.
- `needs_review`: required fields are missing or advisor returned no action.
- `recommended`: advisor returned at least one actionable recommendation.
- `failed`: reserved for future explicit tick failure responses.

Recommended workflow:

1. Save a calibrated capture profile.
2. Start a realtime capture session with inbox disabled.
3. Click `Проверить сейчас`.
4. Check cards, parsed fields, missing fields, and warnings.
5. Enable inbox only after the tick reliably produces a good situation.

Current limits:

- The recommendation quality depends on the existing solved library or fallback settings.
- OCR mistakes can still make the parsed situation invalid.
- The manual tick endpoint captures the current screen; it is intended for debugging/training workflows.
- This is not a permission bypass for live online poker rooms; use it in modes allowed by the site/game rules.
