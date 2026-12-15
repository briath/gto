# Phase 185 - Remote Bundle Lease

Goal: keep cloud-reserved spots from being reclaimed during a long Colab build or solve.

Implemented:

- Remote export now assigns an offline lease to reserved batch items.
- Default lease: 240 minutes.
- Bundle JSON records `lease_expires_at`.
- Operators can override the lease:

```powershell
python scripts/export_remote_solver_bundle.py --batch-id 4 --max-items 25 --lease-minutes 360 --output remote_io/deep_25.json
```

- An abandoned lease can still be released immediately with `scripts/release_remote_solver_bundle.py`.
