# Phase 100: First Situation To Advice Contract

## Goal

Turn the existing advisor, solver cache, spot library, and fallback logic into a stable end-to-end app contract: send a poker situation and receive a clear recommendation.

## Implemented

- Added `POST /decision/advice`.
- Added `DecisionResponse` and `DecisionActionOption`.
- Added Russian summary/explanation/source labels.
- Added action categories: best, plus-EV, mixed, minus-EV, unavailable.
- Added next-step guidance for exact, similar, queued, fallback, unsupported, and missing answers.
- Updated Decision Advisor UI to use the stable advice endpoint.
- Added docs:
  - `docs/decision-contract.md`
  - `docs/how-to-get-advice.md`
- Added regression tests for exact library answer, missing solution, and fallback.

## Why It Matters

The project now has a single practical interface for the main product goal. Internal solver details can evolve, while UI, tests, and future AI explanation layers can rely on `/decision/advice`.

## Still Not Covered

- A large precomputed GTO database.
- Full ICM/PKO/final-table strategy.
- Guaranteed exact answer for every possible NLHE spot.
- Automatic API server startup from the frontend.
- Realtime overlay or automated action execution.
