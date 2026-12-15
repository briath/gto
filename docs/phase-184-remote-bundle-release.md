# Phase 184 - Remote Bundle Release

Goal: immediately recover reserved spots when a Colab or cloud solve is abandoned.

Implemented:

- Added `scripts/release_remote_solver_bundle.py`.
- The command validates the bundle and returns its still-reserved batch items to `queued`.
- Already completed, failed, or reassigned items are skipped safely.
- Added regression coverage.

Release an abandoned bundle:

```powershell
python scripts/release_remote_solver_bundle.py --input remote_io/bundle.json
```
