# Phase 9: Real EV Extraction Contract

Phase 9 investigates TexasSolver EV availability and prepares the app to consume real per-action EV when a solver output provides it.

## Implemented

- Inspected TexasSolver console source for EV/value/payoff data.
- Documented current EV findings in `docs/texas-solver-ev-source-map.md`.
- Added parser support for EV-like action arrays:
  - `action_evs_bb`
  - `action_evs`
  - `action_ev`
  - `action_values`
  - `children_utilities`
  - `evs`
- Supports both direct arrays and combo-keyed maps:
  - `"action_evs_bb": [0.1, 0.2]`
  - `"action_evs_bb": {"AsQs": [0.1, 0.2]}`
- Ranks recommendations by EV when EV is present.
- Falls back to GTO frequency ranking when EV is absent.
- Adds metadata:
  - `has_real_ev`
  - `has_approx_ev`
  - `has_ev_like_fields`
  - `ev_source`
  - `ev_unit`
- UI now distinguishes:
  - `EV солвера`
  - `EV приближенно`
  - `EV недоступен`

## Current Real Solver Status

The current TexasSolver `dump_result` output still does not include real per-action EV. It includes strategy frequencies. That means the real solver path still returns:

```json
{
  "has_real_ev": false,
  "ev_source": "not_available",
  "has_real_frequencies": true,
  "frequency_source": "texas_solver_strategy"
}
```

If a future TexasSolver patch emits `action_evs_bb`, the existing parser will immediately use it.

## Why This Matters

GTO frequency answers the question:

> How often should this combo choose each action in equilibrium?

EV answers a different question:

> How profitable is each available action?

For a GTO Wizard-like app, both are important. Phase 9 makes the UI and backend stop pretending frequency is EV, while preparing the data contract for real EV.

## Still Not Supported

- C++ patch that exposes EV from TexasSolver.
- A verified post-training EV evaluation pass.
- ICM EV, tournament bubble/ITM/final table EV.
- Multiway EV.
- EV calculation across arbitrary future-street chance nodes.
