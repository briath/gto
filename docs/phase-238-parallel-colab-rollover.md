# Phase 238: Parallel Colab Rollover

After every lane result from a parallel off-table Colab plan has been moved
into `remote_io`, one command imports that wave and reserves the next one:

```powershell
python scripts/rollover_parallel_colab_plan.py `
  --plan remote_io/colab_6h_round01.plan.json `
  --next-plan-id colab_6h_round02
```

The rollover refuses to reserve new tasks while an expected result file is
missing or an imported solver task failed. This keeps cloud waves
non-overlapping and auditable.
