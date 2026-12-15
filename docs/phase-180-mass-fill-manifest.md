# Phase 180 - Mass Fill Manifest

Goal: grow the exact-solution database through configuration instead of runner edits.

Implemented:

- Added `config/kb_seed/mass_fill_plan.json`.
- `scripts/run_mass_seed_fill_plan.ps1` loads its default config queue from the manifest.
- Automatic seed-config discovery ignores service JSON files such as the manifest.
- Explicit `-Configs` overrides remain available for targeted fills.
- The initial manifest keeps the active sequence:
  - first BTN vs BB flop 1000 pack;
  - adjacent-board BTN vs BB flop 1000 pack;
  - deep-stack BTN vs BB flop 1000 pack.
- Added regression tests.

To append a reviewed pack, add its config path to `configs` and launch:

```powershell
.\scripts\start_kb_mass_fill.ps1
```
