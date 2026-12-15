# Phase 209: Offline JSON Analysis Runbook

Phase 209 verifies and documents the practical off-table JSON workflow.

## Verified

- One JSON sent to the running compact API returns `ready / library`.
- The response includes exact TexasSolver EV, frequencies, Russian
  explanations, negative alternatives, and stack-pressure context.
- A strict batch run over five exported solved JSON files returns `5 / 5`
  exact library answers with no fallback and no errors.

## Added

- `docs/offline-json-analysis-runbook.md`.
- Optional `--output` path for `scripts/answer_json_batch.py`.
