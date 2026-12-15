# Phase 188 - Remote Bundle Audit

Goal: make Colab reservations observable before launching, importing, or releasing cloud work.

Implemented:

- Added `scripts/audit_remote_solver_bundles.py`.
- Reports each bundle:
  - bundle and worker IDs;
  - task count;
  - lease expiration;
  - database item status distribution;
  - active reserved count;
  - matching result file and result counts;
  - state: active, expired, result ready, completed locally, or released/reclaimed.
- Returns a non-zero exit code when an expired reservation still needs operator attention.
- Added regression coverage.

Usage:

```powershell
python scripts/audit_remote_solver_bundles.py
python scripts/audit_remote_solver_bundles.py --json
```
