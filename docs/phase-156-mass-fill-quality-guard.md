# Phase 156 - Mass Fill Quality Guard

Goal: catch weak knowledge-base rows while long solving is running.

Implemented:

- Mass fill status now warns when a build has done solutions that are not:
  - validated;
  - backed by solver EVs;
  - marked as real solver output.
- `scripts/kb_mass_fill_status.py` supports `--strict-quality`.
- The normal status command remains non-blocking unless failed items exist.

Example:

```powershell
python scripts/kb_mass_fill_status.py --strict-db --strict-quality --config config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

Why this matters:

- A GTO-like answer should come from validated, EV-backed, real solver records.
- During long runs, one bad row should be visible early instead of discovered after thousands of spots.
- We can keep filling the database while still seeing quality drift.
