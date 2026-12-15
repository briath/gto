# Phase 160 - Decision JSON KB Smoke

Goal: prove that solved knowledge-base rows can answer the same kind of JSON table state the user will send.

Implemented:

- Added a helper that converts an internal solved `PokerSituation` back into external `/decision/from-json` payload shape.
- Added `scripts/smoke_decision_json_from_kb.py`.
- The smoke script finds a usable solved row from a seed config, rebuilds JSON input, calls the decision endpoint function, and prints the answer.
- Added a roundtrip test for generated seed situations.

Example:

```powershell
python scripts/smoke_decision_json_from_kb.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --require-ready
```

Why this matters:

- The database is only useful if a user-provided JSON situation can route to a ready library answer.
- This script is a quick production-style readiness check while long solver fills are running.
