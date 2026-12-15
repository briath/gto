# Phase 27: Study Progress Dashboard

Phase 27 adds study progress statistics on top of the review queue.

## Goal

The user can see how study is going: open marks, due marks, reviewed marks, status distribution, poker context distributions, daily review counts, and top due items.

## Implemented

- Progress endpoint:

```http
POST /study-review/progress
```

- Request filters:
  - `date_from`
  - `date_to`
  - `mark_types`
  - `statuses`
- Response includes:
  - total/open/due/done/snoozed/archived counts
  - reviewed count
  - average review count
  - mark type distribution
  - status distribution
  - street distribution
  - position family distribution
  - action-line distribution
  - range-profile distribution
  - board/hero tag distributions
  - daily review counts
  - top due items
- Frontend component:
  - `StudyProgressPanel`
- Top due items can open the shared solution detail panel.

## Current Limits

- No charts library yet.
- No streaks or goals yet.
- No spaced repetition scoring yet.
- No automatic leak detection yet.

## Next Step

Phase 28 should add richer review analytics: date filters in the UI, simple trend cards, and a leak-focused breakdown by action line and range profile.
