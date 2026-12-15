# Phase 169 - KB Runtime Health

Goal: check the persistent solution database with one command.

Implemented:

- Added `build_kb_runtime_health`.
- Added `scripts/check_kb_runtime_health.py`.
- Report includes:
  - database reachability and backend;
  - persistent Postgres check;
  - spot, build, and solution counts;
  - done, validated, warning-quality, and real-EV solution counts;
  - mass-fill totals;
  - operational warnings.
- Database connection failures return a clear Docker/Postgres recovery hint.

Example:

```powershell
python scripts/check_kb_runtime_health.py --require-postgres --config config/kb_seed/btn_vs_bb_flop_mass_1000.json
```
