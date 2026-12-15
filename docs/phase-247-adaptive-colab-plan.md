# Phase 247: Adaptive Colab Plan

Future off-table cloud plans can be sized directly from archived solver
measurements:

```powershell
python scripts/prepare_adaptive_parallel_colab_plan.py `
  --plan-id colab_retry_round03 `
  --lanes 4 `
  --hours 2 `
  --workers 2
```

The command reuses the standard non-overlapping revision-guarded reservation
pipeline. Archived solve performance selects the lane size; the fallback rate
is used only when no compatible sample exists.
