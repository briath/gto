# Phase 90 - Realtime Capture Session v1

Goal: turn the capture calibration tools into a repeatable realtime loop.

Implemented:

- API session manager for starting, listing, reading, and stopping capture sessions.
- Timed background loop with a minimum 1000 ms interval.
- Screenshot capture through `mss` plus saved PNG artifacts.
- Per-tick OCR region testing and card recognition.
- Text assembly for decision inbox input, including hero cards, board cards, positions, and OCR text.
- Optional auto-send into `/decision/inbox`.
- Capture calibration UI controls for starting/stopping sessions and viewing the latest tick.

Current limits:

- Sessions are in-memory and disappear when the API process restarts.
- Background loop has no progress stream yet; the UI polls status/last tick.
- Screen capture depends on local desktop permissions and installed `mss`/`Pillow`.
- OCR/card quality still depends on region calibration, templates, and hints.

Useful endpoints:

- `POST /capture/sessions/start`
- `GET /capture/sessions`
- `GET /capture/sessions/{session_id}`
- `GET /capture/sessions/{session_id}/last-tick`
- `POST /capture/sessions/{session_id}/stop`

Recommended workflow:

1. Calibrate regions and save the profile.
2. Check OCR/card preview on a static screenshot.
3. Start a realtime capture session with `auto_send_inbox=false`.
4. Watch last tick text/cards/warnings.
5. Enable `auto_send_inbox=true` only after ticks produce stable text.
