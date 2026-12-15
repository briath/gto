# Phase 39: DB Inventory And Priority

Phase 39 makes the local knowledge base easier to trust before we grow it further.

## Goal

The app now distinguishes the useful real EV-backed build from older demo or diagnostic data. This matters because Real Answer should not silently choose a fake or low-quality answer when a validated TexasSolver answer exists for the same spot family.

## Implemented

- Added `GET /knowledge-base/inventory`.
- Added build usage labels:
  - `active`: completed, fully solved, validated, and EV-backed.
  - `candidate`: real build that still needs completion or verification.
  - `diagnostic`: real build with warnings, missing EVs, failures, or partial quality issues.
  - `demo`: fake/mock build used only for UI and pipeline checks.
- Added global solution counters: total, real, demo, validated, and EV-backed.
- Added duplicate spot-id count per KB pack.
- Strengthened exact Real Answer priority:
  - real solver first;
  - then validated/ok quality;
  - then real TexasSolver action EVs;
  - then requested config;
  - then newest solution.
- Strengthened similar-answer priority with the same quality/source logic.
- Added UI inventory display in the Knowledge Base panel.

## Current Local Inventory

- Active: `kb_e24364c48ba9437d`.
- Diagnostic: `kb_fab686baf11f4a1c`.
- Demo: `kb_ce32c7a8737141a5`.
- Total solutions: `52`.
- Real solutions: `28`.
- Demo solutions: `24`.
- Validated EV-backed solutions: `24`.

## Why This Helps

Before Phase 39, old fake/demo answers and older warning real answers could remain in the database next to the good build. The app already preferred real over demo, but it did not fully rank by quality and EV source. Now the safest local answer wins.

## Verification

Run backend checks on a separate test DB:

```powershell
$env:DATABASE_URL='sqlite:///./phase39_regression_test.db'
python -m pytest apps/api/tests/test_phase31_real_answer.py apps/api/tests/test_phase32_spot_matching.py apps/api/tests/test_phase35_real_source_priority.py apps/api/tests/test_phase39_inventory_priority.py -q
```

Run frontend build:

```powershell
cd apps/web
npm run build
```

Check the live local inventory:

```powershell
$env:PYTHONPATH='apps/api'
python -c "from fastapi.testclient import TestClient; from app.main import app; import json; c=TestClient(app); print(json.dumps(c.get('/knowledge-base/inventory').json(), ensure_ascii=False, indent=2))"
```

## Next Step

Phase 40 should add an explicit archive/cleanup flow for demo and diagnostic KB builds. We should not delete old builds automatically yet, but the UI/API can mark them as non-primary and optionally hide them from normal recommendation workflows.

## Phase 40 Follow-Up

Phase 40 is now implemented. The old diagnostic and demo builds are archived:

- `kb_fab686baf11f4a1c`;
- `kb_ce32c7a8737141a5`.

The primary active build remains `kb_e24364c48ba9437d`.
