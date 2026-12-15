# Phase 167 - Batch JSON Answer CLI

Goal: answer many table-state JSON files in one run.

Implemented:

- Added `scripts/answer_json_batch.py`.
- Accepts one or more files or directories.
- Outputs compact answer JSON for every input file.
- Includes summary counts for ready, queued, fallback, and error results.
- Optional `--fail-on-missing` exits non-zero unless every file returns `ready/library`.
- Added CLI regression test.

Example:

```powershell
python scripts/answer_json_batch.py examples/decision_json
```

Use this for:

- checking a folder of captured spots;
- validating that newly filled KB rows answer real inputs;
- future automation around hand-history imports.
