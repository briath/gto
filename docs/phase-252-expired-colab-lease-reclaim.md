# Phase 252: Expired Colab Lease Reclaim

Phase 252 makes the off-table exact-solver queue recover automatically after a computer sleep, shutdown, lost Colab runtime, or abandoned cloud lane.

## Behavior

- `scripts/reclaim_expired_remote_solver_bundles.py` audits remote bundle files.
- Only bundles whose reservation lease expired are considered.
- A default 15-minute grace period avoids reclaiming a result during a small upload delay.
- Reserved PostgreSQL tasks are returned to `queued`.
- Late Colab results remain safe because result import is revision-guarded and idempotent.
- `scripts/watch_colab_result_inbox.ps1` now reclaims expired leases before each result-inbox scan.

## Manual Command

```powershell
python scripts/reclaim_expired_remote_solver_bundles.py --directory remote_io
```

## Files

- `apps/api/app/core/remote_bundle_audit.py`
- `scripts/reclaim_expired_remote_solver_bundles.py`
- `scripts/watch_colab_result_inbox.ps1`
- `apps/api/tests/test_phase252_expired_remote_bundle_reclaim.py`
