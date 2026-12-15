# Phase 93 - Capture Feedback Loop

Goal: turn reviewed capture ticks into actionable improvement work.

Implemented:

- Review payload now supports corrected text, corrected cards, corrected situation, quality label, expected action, and correction source.
- Replay endpoint:
  - `POST /capture/ticks/{source_ref}/replay-correction`
- Replay compares original and corrected results:
  - original/corrected validity
  - original/corrected best action
  - removed/added missing fields
  - confidence delta
  - recommendation changed
  - improvement score
- Feedback task endpoint:
  - `POST /capture/ticks/{source_ref}/feedback-task`
- Feedback task list and status endpoints:
  - `GET /capture/feedback-tasks`
  - `POST /capture/feedback-tasks/{task_id}/status`
- Capture calibration UI now includes corrected text, replay correction, feedback task creation, and task close/ignore actions.

Workflow:

1. Open a weak capture tick.
2. Add corrected text or corrected situation through review.
3. Replay correction.
4. Inspect the diff.
5. Create a feedback task.
6. Fix the underlying region/template/parser/solution issue.
7. Mark the feedback task as `done` or `ignored`.

Current limits:

- Feedback tasks are stored in KB events, not a dedicated issue table.
- Corrected examples are not yet automatically converted into parser tests or card templates.
- Replay uses the current decision advisor settings and may still return fallback recommendations if the solved spot is missing.
