# Phase 178 - Operator Runtime Status

Goal: make long database fill sessions observable with one command.

Implemented:

- Added PID files for newly started decision API and KB fill processes.
- The API launcher starts uvicorn directly and records its persistent Python PID instead of a short-lived shell wrapper.
- Added `scripts/status_pokerbot.ps1`.
- The command reports:
  - decision API and KB fill process state;
  - API availability;
  - PostgreSQL-backed KB health;
  - real-EV, validated, warning, queued, running, done, and failed counts;
  - recent mass-fill log lines.
- Added regression tests for launcher PID persistence and operator status coverage.

Usage:

```powershell
.\scripts\status_pokerbot.ps1
```
