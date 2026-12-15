# Phase 174 - Decision API Launcher

Goal: start the practical JSON advice API with one command.

Implemented:

- Added `scripts/start_decision_api.ps1`.
- Launcher:
  1. verifies Postgres KB runtime;
  2. avoids starting a duplicate listener;
  3. launches Uvicorn in a hidden PowerShell process;
  4. checks `/health`;
     waits up to 20 seconds for API startup;
  5. prints PID, URL, and log path.

Example:

```powershell
.\scripts\start_decision_api.ps1
```

Compact advice endpoint:

```text
POST http://127.0.0.1:8000/decision/from-json/compact
```
