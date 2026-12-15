# Phase 245: Short Colab Retry Wave

The first six-hour parallel off-table Colab wave produced one healthy lane:

- lane 03 completed `303/303` tasks;
- exporter revision: `phase215-descendant-reach-v1`;
- failures: `0`;
- measured wall time: `22147.144` seconds, about `6.15` hours.

Two long lanes and the separate 50-task runtime disappeared without result
files. Their `656` reservations were released back into PostgreSQL without
losing any completed solutions.

Long Colab sessions are now replaced by a shorter retry plan:

```text
remote_io/colab_retry_2h_round02.plan.json
remote_io/colab_retry_2h_round02_lane01_batch4.json
remote_io/colab_retry_2h_round02_lane02_batch5.json
remote_io/colab_retry_2h_round02_lane03_batch3.json
remote_io/colab_retry_2h_round02_lane04_batch13.json
```

Each independent lane contains 81 tasks and targets about 1.69 hours of
solver work with two workers. Upload the latest
`remote_io/pokerbot_colab_worker.zip` and exactly one lane JSON into each
isolated Colab runtime.

Check progress:

```powershell
python scripts/status_parallel_colab_plan.py `
  --plan remote_io/colab_retry_2h_round02.plan.json
```

If only some retry runtimes return results, move the downloaded
`*.result.json` files into `remote_io`, then recover completed and missing
lanes together:

```powershell
python scripts/recover_partial_parallel_colab_plan.py `
  --plan remote_io/colab_retry_2h_round02.plan.json
```
