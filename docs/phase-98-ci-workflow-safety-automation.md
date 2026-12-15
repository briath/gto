# Phase 98 - CI Workflow and Safety Automation

Goal: make the capture quality gate easy to run locally and ready for CI.

Implemented:

- PowerShell shortcut:
  - `scripts/quality_capture.ps1`
- GitHub Actions workflow template:
  - `.github/workflows/capture-quality-gate.yml`
- Pre-change checklist:
  - `docs/pre-change-capture-quality-checklist.md`
- Agent policy:
  - `docs/agent-capture-change-policy.md`
- Report convention:
  - `reports/.gitkeep`
  - `.gitignore` ignores generated `reports/*.json` and `reports/*.md`

Commands:

```powershell
.\scripts\quality_capture.ps1 quick
.\scripts\quality_capture.ps1 api
.\scripts\quality_capture.ps1 strict
```

Modes:

- `quick`: exported fixtures only, skips API, allows warnings.
- `api`: fixture gate plus API gate, allows warnings.
- `strict`: fixture gate plus API gate, warnings fail.

Use `quick` before most parser/OCR/card-recognition edits. Use `api` or `strict` when the backend is running and you want runtime regression inventory included.
