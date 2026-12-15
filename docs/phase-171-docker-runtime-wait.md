# Phase 171 - Docker Runtime Wait

Goal: avoid transient solver failures immediately after Docker Desktop starts.

Implemented:

- Added `wait_for_docker_runtime`.
- Added `scripts/check_docker_runtime.py`.
- Mass-fill workers wait up to 60 seconds for `docker info` before running TexasSolver.
- Added tests for retry success and immediate failure reporting.

Example:

```powershell
python scripts/check_docker_runtime.py --wait-seconds 60
```
