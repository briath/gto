# Phase 28: Review Analytics and Leak Breakdown

Phase 28 turns the study queue into a small analytics layer.

## Why

The previous dashboard showed the current state of marks, but it did not know how the user was actually reviewing them over time. Phase 28 adds a review action log so the app can answer:

- how many spots were reviewed in a period;
- how often the user presses `again`;
- which action-line and range-profile groups collect hard/mistake marks;
- which due items should be opened first.

## Backend

- New table: `study_review_events`.
- Every review action creates an event:
  - `done`
  - `again`
  - `later`
  - `archive`
- `/study-review/progress` now accepts:
  - `period`: `all`, `today`, `7d`, `30d`, `custom`
  - `date_from` and `date_to` for custom periods
  - mark type and status filters
- The response now includes:
  - action counts for the selected period;
  - `again_rate`;
  - `hard_mistake_share`;
  - `due_open_ratio`;
  - `leak_breakdown` grouped by street, action line, and range profile.

## Frontend

`StudyProgressPanel` now has period controls, mark/status filters, trend cards, daily review counts, top due items, and a leak-focused breakdown.

## Still Not Supported

- Real chart visualizations.
- Goal tracking and streaks.
- Weighted leak severity based on EV loss.
- Automatic recommendations like “drill this exact spot pack next”.
