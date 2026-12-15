# Phase 157 - Solution Quality Repair

Goal: repair saved solution metadata without recomputing the poker spot.

Implemented:

- Added a quality repair core module.
- Added `scripts/repair_solution_quality.py`.
- The repair tool re-evaluates saved `analysis_json` against the saved spot situation.
- It can update `solution_records.quality_status` and `solution_records.ev_source`.
- It can list non-validated/non-EV-backed done rows with `--issues`.
- Dry-run is the default; `--apply` writes changes.
- Tests cover repair of a done solution that has solver EV metadata but missing quality status.

Examples:

Dry-run:

```powershell
python scripts/repair_solution_quality.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

Apply:

```powershell
python scripts/repair_solution_quality.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --apply
```

List issues:

```powershell
python scripts/repair_solution_quality.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --issues
```

Why this matters:

- Long solver fills can produce many usable rows.
- If metadata writing lags or an older code path saved incomplete quality fields, we can repair those rows in-place.
- This is much cheaper than re-solving the same spot.
