# Phase 236: Parallel Colab Plan Status

Parallel cloud work has a compact operator command:

```powershell
python scripts/status_parallel_colab_plan.py --plan remote_io/colab_6h_round01.plan.json
```

It reports each lane reservation state, task count, reserved count, and whether
the matching lane-specific downloaded result is already present in
`remote_io`.
