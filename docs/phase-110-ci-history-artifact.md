# Phase 110: CI History Artifact

Goal: let manual CI advice quality runs compare against previous advice gate history.

## What Was Added

- `workflow_dispatch` inputs:
  - `use_history`
  - `history_guard_mode`
- Best-effort history artifact download before seeded live smoke.
- Seeded live smoke can run with append/compare/history guard in CI.
- Updated history upload as `advice-quality-history`.
- `scripts/ci_advice_history.py` helper for prepare/summarize operations.
- Tests for helper behavior.

## How It Works

On manual workflow runs, the workflow tries to download the latest previous `advice-quality-history` artifact into:

```text
reports/advice_quality_gate_history.json
```

If no previous artifact is available, the run continues and writes the first history entry.

After seeded live smoke, the updated history file is uploaded as the next `advice-quality-history` artifact.

Pull request runs do not use persistent history yet.
