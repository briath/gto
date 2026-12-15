# Phase 242: Compact Seed Build Output

Large persistent seed builds can print a compact JSON summary:

```powershell
python scripts/seed_kb_mvp.py `
  --config config/kb_seed/btn_vs_bb_flop_donk33_expansion_1000.json `
  --mode build `
  --solver-kind texas_solver `
  --summary-only
```

The build still stores every generated spot in PostgreSQL, while terminal
output omits the long spot and solution ID arrays.
