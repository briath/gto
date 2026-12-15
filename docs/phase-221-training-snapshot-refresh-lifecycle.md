# Phase 221: Training Snapshot Refresh Lifecycle

The validated JSONL export CLI now removes the matching invalidation marker
only after a fresh dataset and manifest have been written successfully.

Until the corrected exact-solution queue is sufficiently populated, the old
snapshot remains visibly invalidated. After the re-solve completes, run:

```powershell
python scripts/export_solver_training_dataset.py
```
