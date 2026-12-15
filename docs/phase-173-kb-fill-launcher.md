# Phase 173 - KB Fill Launcher

Goal: restart large database fills with one command after a reboot.

Implemented:

- Added `scripts/start_kb_mass_fill.ps1`.
- Launcher:
  1. waits for Docker engine;
  2. starts persistent Postgres with Docker Compose;
  3. checks KB runtime health;
     existing retryable failed items are reported but do not block startup;
  4. launches the multi-config fill plan in a hidden PowerShell process;
  5. prints PID and log path.
- Added a regression test for the launcher contract.

Example:

```powershell
.\scripts\start_kb_mass_fill.ps1
```

Status:

```powershell
python scripts/check_kb_runtime_health.py --require-postgres --config config/kb_seed/btn_vs_bb_flop_mass_1000.json
```
