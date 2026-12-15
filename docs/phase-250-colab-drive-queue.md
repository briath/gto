# Phase 250: Colab Drive Queue

Phase 250 reduces the manual work required for standard Google Colab runtimes while preserving revision-guarded exact-solver imports.

## Goal

Use standard Colab as an off-table exact-solver worker without repeatedly uploading archives, selecting bundles, renaming downloads, or importing results by hand.

## Supported Workflow

1. Reserve a non-overlapping parallel Colab plan as before.
2. Stage that existing plan into a local Google Drive synced folder:

```powershell
python scripts/stage_colab_drive_plan.py `
  --plan remote_io/colab_retry_2h_round02.plan.json `
  --drive-dir "<local Google Drive path>\PokerBOT\remote_io"
```

3. Wait until Google Drive uploads the staged files.
4. In Drive, open one generated notebook from `PokerBOT/remote_io/notebooks` per Colab runtime.
5. Choose `Runtime -> Run all`.
6. Each notebook mounts Drive, downloads its assigned inputs, builds Linux TexasSolver, solves exactly one lane, and uploads its named result into `PokerBOT/remote_io/results`.
7. Start the local Drive result watcher once:

```powershell
.\scripts\start_colab_drive_result_sync.ps1 `
  -DriveDir "<local Google Drive path>\PokerBOT\remote_io"
```

The watcher copies returned result files into local `remote_io`. The existing Colab inbox monitor then performs revision checks, idempotent PostgreSQL import, and archival.

## Prepared Local Staging Folder

When Google Drive for desktop is not installed yet, stage into:

```powershell
python scripts/stage_colab_drive_plan.py `
  --plan remote_io/colab_retry_2h_round02.plan.json `
  --drive-dir remote_io/drive_queue_staging
```

Upload the contents of `remote_io/drive_queue_staging` to Drive folder `MyDrive/PokerBOT/remote_io`.

## Safety Properties

- The staging tool reuses existing reservations and does not reserve more tasks.
- Every generated notebook is pinned to one lane bundle.
- Results retain the existing exporter-revision and bundle-ID guards.
- Local result synchronization is idempotent.
- A differing same-name result is reported as a conflict and is never overwritten.

## Standard Colab Boundary

Standard managed Colab still requires a person to open a runtime and start the notebook. Browser login and `Run all` automation are intentionally not implemented. Google documents that managed runtimes prioritize interactive usage and may terminate without warning. Full unattended scheduled execution belongs on Colab Enterprise or another controlled cloud runtime.

## Files

- `apps/api/app/core/colab_drive_queue.py`
- `scripts/stage_colab_drive_plan.py`
- `scripts/sync_colab_drive_results.py`
- `scripts/watch_colab_drive_results.ps1`
- `scripts/start_colab_drive_result_sync.ps1`
- `apps/api/tests/test_phase250_colab_drive_queue.py`
