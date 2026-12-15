# Phase 111: MVP Scope Gate

Goal: make the first usable GTO-like product target explicit and machine-checkable.

## What Was Added

- MVP scope id: `mvp_btn_bb_srp_flop_30_40bb_v1`.
- Backend scope rules in `apps/api/app/core/mvp_scope.py`.
- `GET /mvp/readiness` for current database readiness.
- `POST /mvp/check-situation` for checking whether a submitted `PokerSituation` belongs to the first MVP.
- Documentation in `docs/mvp-scope.md` and `docs/mvp-readiness-checklist.md`.
- Tests for accepted/rejected MVP situations and readiness response shape.

## MVP Definition

The first MVP is intentionally narrow:

- NLHE tournament chipEV.
- Heads-up only.
- BTN vs BB.
- Single-raised-pot shaped flop.
- BB checks to BTN on the flop.
- Effective stack around 30bb or 40bb.
- Exact advice is trusted only from local solved library records that are real-solver, validated, and EV-backed.

## Why This Matters

Before this phase, the project had many components, but the product target was spread across docs and code. Phase 111 creates a clear line between:

- situations the current MVP is trying to answer well;
- situations that should be queued, studied later, or rejected as outside scope;
- answers that are exact enough to trust as solver-backed study output.

## Still Not Supported

- Full GTO Wizard coverage.
- Preflop, turn, river, ICM, PKO, bubble, ITM, final table.
- Multiway.
- Treating `similar_library` or `mock_fallback` as exact GTO.
- Production-safe realtime poker-room overlay usage.
