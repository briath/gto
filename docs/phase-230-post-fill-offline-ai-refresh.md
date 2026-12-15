# Phase 230: Post-Fill Offline AI Refresh

The corrected exact library now has a one-command offline AI refresh pipeline:

```powershell
python scripts/run_post_fill_training_refresh.py
```

The command blocks until every pack in `config/kb_seed/mass_fill_plan.json` is
complete. It then:

1. exports corrected validated TexasSolver JSONL rows;
2. clears the obsolete snapshot invalidation marker;
3. audits rows and creates train, validation, test, and unopened shadow splits;
4. trains a converged-target MLP experiment;
5. evaluates and compares it with exact labels;
6. runs the quality gate;
7. writes a reproducible model manifest.

The approximate model remains offline even if the gate passes. Exact
PostgreSQL lookup stays authoritative until a separately reviewed API-fallback
phase is implemented.
