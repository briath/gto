# Phase 176 - Ready KB JSON Export

Goal: create ready-to-send JSON examples from solved real-solver rows.

Implemented:

- Added `export_ready_decision_json_samples`.
- Added `scripts/export_ready_kb_json_samples.py`.
- Exported files use the external `/decision/from-json/compact` input format.
- Only done rows with real TexasSolver EV and `validated` or `warning` quality are exported.
- Added export regression test.

Example:

```powershell
python scripts/export_ready_kb_json_samples.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --limit 5
```

Then ask the API:

```powershell
.\scripts\ask_decision.ps1 -Path examples\decision_json\ready_kb\<file>.json
```
