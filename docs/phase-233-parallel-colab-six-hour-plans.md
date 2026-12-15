# Phase 233: Parallel Colab Six-Hour Plans

The validated revision-guarded Colab smoke solved 5 spots in 321.447 seconds
with 2 workers. That is about 56 spots per hour. A conservative six-hour lane
uses 303 reserved spots with a 90% utilization factor.

Prepare several independent lanes:

```powershell
python scripts/prepare_parallel_colab_plan.py `
  --plan-id colab_6h_round01 `
  --lanes 3 `
  --hours 6 `
  --workers 2 `
  --seconds-per-item 128 `
  --batch-id 4 `
  --batch-id 5 `
  --batch-id 6
```

Each lane reserves different PostgreSQL tasks and carries the mandatory
`solver_exporter_revision`. Use one isolated Colab runtime per lane. Upload
`pokerbot_colab_worker.zip` and exactly one lane JSON into each runtime.

The notebook automatically downloads the lane-specific `expected_result_file`
recorded in the generated plan. Move the downloaded files into `remote_io`,
then import every available result idempotently:

```powershell
python scripts/status_parallel_colab_plan.py --plan remote_io/colab_6h_round01.plan.json
python scripts/ingest_parallel_colab_plan.py --plan remote_io/colab_6h_round01.plan.json
```

If the cloud sessions are abandoned, return unfinished reservations:

```powershell
python scripts/release_parallel_colab_plan.py --plan remote_io/colab_6h_round01.plan.json
```
