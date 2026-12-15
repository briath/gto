# Phase 210: Training Snapshot Freshness

Phase 210 reports whether the exported exact-solver training snapshot is behind
the continuously growing PostgreSQL knowledge base.

## Added

```powershell
python scripts/status_training_snapshot.py
```

The report includes:

- validated real TexasSolver rows currently stored in PostgreSQL;
- rows in the latest exported training snapshot;
- row gap;
- snapshot creation time;
- freshness status.

Use the report before retraining an offline approximate model.
