# Phase 24: Solution Detail Viewer

Phase 24 adds detailed viewing for solved and unsolved library nodes.

## Goal

Phase 23 made nodes searchable. Phase 24 makes them studyable: a user can open a search result and inspect the full strategy summary, action EVs, solver metadata, settings, and pack context.

## Implemented

- Solved solution detail endpoint:

```http
GET /spot-library/solutions/{solution_id}/detail
```

- Generated spot detail endpoint:

```http
GET /spot-library/spots/{spot_id}/detail?config_id=...
```

- Response schemas:
  - `SolutionPackContext`
  - `SolutionDetailResponse`
- Detail response includes:
  - spot definition
  - solver config
  - solution record when present
  - parsed `DecisionAnalysis`
  - parsed `PokerSituation`
  - parsed `SolverSettings`
  - pack context and tags
  - status
  - recommended action
  - all action evaluations
  - quality status
  - EV source
  - node path
  - range profile
  - run directory
- Frontend API functions:
  - `getSolutionDetail`
  - `getSpotSolutionDetail`
- UI components:
  - `SolutionDetailPanel`
  - `SolutionLibraryBrowser` now has an `Открыть` action for each result.

## Solved vs Unsolved

If a search result has `solution_id`, the UI opens the solved solution detail endpoint.

If a generated spot does not have a saved solution yet, the UI opens the spot detail endpoint with `spot_id + config_id`. The response still includes situation, settings, pack context, node path, and range profile, but `analysis` and `solution` are empty.

## Current Limits

- No side-by-side config comparison yet.
- No graphical solver tree viewer yet.
- No range matrix embedded in the detail panel yet.
- No AI-generated explanation of why the strategy is preferred yet.

## Phase 25 Follow-Up

Phase 25 added comparison and review tools: compare two solver configs, show strategy deltas, and mark spots for later study.
