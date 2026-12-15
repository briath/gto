# Phase 32: Spot Matching

Phase 32 adds similar-spot lookup to Real Answer mode.

## Why

Exact lookup by `spot_id + config_id` is useful, but too strict. A user may enter a spot that is strategically close to a solved one but has different exact board or hero cards. Spot matching makes the existing solution library more useful while keeping the answer honest.

## Backend

New module:

```text
apps/api/app/core/spot_matching.py
```

Real Answer now checks sources in this order:

1. Exact library solution.
2. Exact decision cache.
3. Similar saved library solution.
4. Solver queue.
5. Mock fallback.
6. No solution.

## Similarity Features

The v1 matcher scores:

- same street;
- same position family;
- exact or partly compatible action line;
- board texture overlap;
- hero bucket overlap;
- stack depth closeness;
- pot size closeness;
- solver kind;
- settings hash.

The response includes:

- `similarity_score`;
- `matched_spot_id`;
- `matched_solution_id`;
- `match_reasons`;
- `match_warnings`.

## Honesty Rule

`similar_library` is not an exact GTO answer. It is a nearby reference. For serious exact study, queue or solve the exact spot.

## Frontend

`RealAnswerPanel` now supports:

- enable/disable similar matching;
- queue exact solve while showing similar answer;
- min similarity control;
- matched spot and solution ids;
- reasons and warnings.

## Still Not Supported

- Learned embedding-based matching.
- Preflop matching.
- Multiway matching.
- EV-loss based confidence.
- Advanced action-tree compatibility.
