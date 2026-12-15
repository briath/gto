# Phase 99: Capture Quality DX Hardening

## Goal

Make the capture quality gate easier to run locally and safer to operate in CI before the regression corpus becomes large.

## Implemented

- Added `--dry-run` to `scripts/run_capture_quality_gate.py`.
- Added `--require-fixtures` so strict runs can fail when no exported capture regression cases exist.
- Expanded JSON/Markdown reports with mode, options, generated time, fixture stdout tail, API checks, failures table, and dry-run plan.
- Improved PowerShell wrappers with help output, Python availability checks, selected-mode logging, and clearer failure messages.
- Added CI dry-run validation and workflow concurrency.
- Added quickstart documentation in `docs/capture-quality-gate-quickstart.md`.
- Added tests for dry-run behavior, strict fixture enforcement, Markdown report details, and command planning.

## Why It Matters

This phase makes capture safety checks practical for daily development. A developer can now see what will run, generate readable reports, and later flip the project into strict fixture mode once the spot database and capture corpus are mandatory.

## Still Not Covered

- Automatic API server startup for the `api` and `strict` modes.
- Mandatory fixture corpus in CI.
- Historical quality trend charts.
- Pull request comments with report summaries.
