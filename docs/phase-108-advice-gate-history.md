# Phase 108: Advice Gate History

Goal: make advice quality checks track local history, not only a single run.

## What Was Added

- Opt-in history JSON file for compact advice quality gate run summaries.
- `--append-history`, `--compare-history`, `--history-json`, and `--history-limit` in `scripts/run_advice_quality_gate.py`.
- `-AppendHistory`, `-CompareHistory`, `-HistoryJson`, and `-HistoryLimit` in `scripts/quality_advice.ps1`.
- History comparison block in JSON and Markdown reports.
- Safe compact history entries without debug tokens, full pytest stdout, or full audit event payloads.
- Tests for history entry safety, append/limit behavior, comparison deltas, and Markdown rendering.

## Local Example

```powershell
.\scripts\quality_advice.ps1 api `
  -SeedSetupFixtures `
  -CleanupSeededFixtures `
  -FetchDebugAudit `
  -AppendHistory `
  -CompareHistory
```

Default history path:

```text
reports/advice_quality_gate_history.json
```

CI does not persist history yet. This phase keeps history local and opt-in so it does not add artifact download/upload complexity.
