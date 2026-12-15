# Phase 3: Decision Engine, Cache, and Solver Adapter Skeleton

Phase 3 turns the analyzer from a direct mock call into a decision pipeline.

Implemented flow:

1. Validate `PokerSituation`.
2. Normalize it into a canonical spot representation.
3. Build a SHA-256 cache key.
4. Check `analysis_cache`.
5. Return cached analysis with `source="cache"` on hit.
6. Run `MockDecisionEngine` on miss.
7. Save the mock analysis to SQLite.
8. Return the analysis with `source="mock"`.

## Why Cache Exists

Real poker solvers are not instant for arbitrary NLHE tournament spots. The eventual realtime-feeling product should answer from cache or from an approximation model first, then solve new spots in the background.

## Tables

- `analysis_cache`: persisted decision analyses keyed by normalized situation.
- `solve_jobs`: queued solver jobs for future worker/solver integration.

Default database:

```text
sqlite:///./pokerbot.db
```

Override with:

```powershell
$env:DATABASE_URL="sqlite:///./custom.db"
```

## Source Values

- `mock`: deterministic placeholder engine.
- `cache`: previously stored analysis.
- `solver`: reserved for real solver output.
- `approx_model`: reserved for a trained fast approximation model.

## Reset Local SQLite

Stop the API, delete `pokerbot.db`, then start the API again. Tables are created on startup.

