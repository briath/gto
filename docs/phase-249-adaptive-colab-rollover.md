# Phase 249: Adaptive Colab Rollover

A completed short off-table Colab wave can now be imported and followed by a
new adaptively sized wave with one command:

```powershell
python scripts/rollover_adaptive_parallel_colab_plan.py `
  --plan remote_io/colab_retry_2h_round02.plan.json `
  --next-plan-id colab_retry_2h_round03
```

The command refuses to continue when any result file is missing, incomplete,
duplicated, mismatched, or contains failed tasks. For partial cloud runs, use
`scripts/recover_partial_parallel_colab_plan.py` instead.
