# Phase 246: Colab Performance Report

Archived revision-compatible off-table Colab results now drive a reproducible
performance report:

```powershell
python scripts/report_colab_performance.py --hours 2 --workers 2
```

The report ignores stale, partial, and failed artifacts. It calculates CPU
seconds per solved spot and recommends a conservative task count for the next
lane instead of relying on a hand-entered estimate.
