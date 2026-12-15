# Phase 165 - Compact Decision Response

Goal: provide a small answer contract for the practical AI tool.

Implemented:

- Added `compact_decision_json_response`.
- `scripts/answer_from_json.py` now supports `--compact`.
- `scripts/smoke_decision_json_from_kb.py` now supports `--compact`.
- Compact output keeps:
  - status/source/confidence;
  - summary and explanation;
  - best, plus-EV, mixed, minus-EV, bad actions;
  - legal actions;
  - warnings/errors;
  - spot/solution/job ids;
  - stack pressure.
- Compact output removes heavy nested debug payloads like `advisor_response`, full solution detail, and normalized solver keys.

Example:

```powershell
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_real_seed_20bb.json --compact
```
