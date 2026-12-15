# Phase 168 - Exact-Only Batch Coverage

Goal: measure exact knowledge-base coverage without similar/fallback answers hiding gaps.

Implemented:

- `scripts/answer_json_batch.py` now supports `--exact-only`.
- Exact-only mode forces:
  - `allow_similar = false`;
  - `allow_mock_fallback = false`;
  - `auto_queue = false`.
- Added regression test to ensure similar answers are disabled.

Example:

```powershell
python scripts/answer_json_batch.py examples/decision_json --exact-only --fail-on-missing
```

Use this when checking whether the database already contains exact answers for a set of JSON situations.
