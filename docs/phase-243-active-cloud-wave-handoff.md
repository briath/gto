# Phase 243: Active Cloud Wave Handoff

The first parallel off-table cloud wave is active:

- `colab_6h_round01_lane01_batch4.json`: 303 tasks;
- `colab_6h_round01_lane02_batch5.json`: 303 tasks;
- `colab_6h_round01_lane03_batch6.json`: 303 tasks;
- `btn_vs_bb_flop_next_colab_50_revision_guarded_01.json`: 50 tasks.

The local inbox monitor is running. After Colab downloads each lane-specific
`*.result.json`, move the files into `remote_io`. The monitor imports and
archives them idempotently.

Inspect the three-lane plan:

```powershell
python scripts/status_parallel_colab_plan.py --plan remote_io/colab_6h_round01.plan.json
```

After all three long-lane result files are present, import them again
idempotently and reserve the next non-overlapping six-hour wave:

```powershell
python scripts/rollover_parallel_colab_plan.py `
  --plan remote_io/colab_6h_round01.plan.json `
  --next-plan-id colab_6h_round02
```

Upload the newly generated `colab_6h_round02_lane*.json` files into separate
Colab runtimes together with the latest `remote_io/pokerbot_colab_worker.zip`.

The persistent PostgreSQL exact-fill target is now 14,000 reviewed flop
study spots. Four additional expansion batches are already queued:

- batch 13: BB facing BTN c-bet 75%, 1,000 tasks;
- batch 14: BB facing BTN c-bet 33%, 1,000 tasks;
- batch 15: BTN facing BB donk 33%, 1,000 tasks;
- batch 16: BTN facing BB donk 75%, 1,000 tasks.
