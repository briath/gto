# Phase 12: User Ranges And Bet Tree Settings

Phase 12 makes solver inputs configurable instead of hardcoding ranges and bet sizes in the backend.

## Implemented

- Added `SolverSettings`.
- Added `SolverAnalysisRequest`.
- Added range validation.
- Added `/solver/analyze`.
- Added `/solver/validate-settings`.
- Solve jobs now store solver settings.
- Cache keys now include solver settings.
- TexasSolver translator uses:
  - IP/OOP ranges
  - bet sizes
  - raise sizes
  - accuracy
  - max iterations
  - thread count
- Frontend now has a solver settings editor.
- Frontend supports range presets and editable range textareas.

## Why This Matters

The same cards and board can produce different EV when ranges or bet trees change. Phase 12 prevents those results from being mixed in cache and lets the user experiment with assumptions.

## Current UI

The UI uses an MVP text-based editor:

- `IP range`
- `OOP range`
- `Bet sizes`
- `Raise sizes`
- `Accuracy`
- `Iterations`
- `Threads`

A future phase can replace the range textareas with a 13x13 hand matrix.

## Still Limited

- No visual range matrix yet.
- No shorthand expansion like `22+`.
- No per-position automatic range library beyond simple presets.
- TexasSolver still covers the current HU flop chipEV scope.
