# Phase 23: Solution Library Browser

Phase 23 adds a searchable browser for the local solution library.

## Goal

After generating spot packs and running batch solves, the app needs a way to find saved solver answers by node context:

```text
position family + street + board tags + hero tags + runout tags + action line + node path + range profile
```

## Implemented

- Search request/response schemas:
  - `SolutionLibrarySearchRequest`
  - `SolutionLibrarySearchItem`
  - `SolutionLibrarySearchResponse`
- Endpoint:

```http
POST /spot-library/search
```

- Filters:
  - `street`
  - `position_family`
  - `board_tags`
  - `hero_tags`
  - `runout_tags`
  - `action_line_tags`
  - `node_path`
  - `range_profile_ids`
  - `solved_status`
  - `quality_status`
  - `limit`
  - `offset`
- Result summaries include:
  - board and hero cards
  - pack/config identity
  - node path
  - range profile
  - solved status
  - recommended action
  - recommended frequency
  - best EV
  - top actions
  - quality status
  - EV source
- Frontend component:
  - `SolutionLibraryBrowser`
- UI filters use existing action-line templates and range profiles.

## Status Semantics

- `solved`: a `solution_record` exists with status `done`.
- `failed`: a `solution_record` exists with status `failed`.
- `unsolved`: no done solution exists yet.
- `all`: no solved-status filter.

For unsolved items, the browser can still show queued/running/skipped/cancelled batch status when a matching batch item exists.

## Current Limits

- Search filters JSON tags in application code.
- Results are based on generated spot pack items.
- No advanced SQL indexing yet.
- No similarity search across related boards.
- No comparison between multiple solver configs yet.

## Phase 24 Follow-Up

Phase 24 added solution detail viewing for actions, EV, frequencies, quality checks, and solver metadata.
