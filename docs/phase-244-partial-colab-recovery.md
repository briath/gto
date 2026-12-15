# Phase 244: Partial Colab Recovery

Colab runtimes can disappear before a long off-table solve finishes. A
partial parallel plan can now be recovered with one command:

```powershell
python scripts/recover_partial_parallel_colab_plan.py `
  --plan remote_io/colab_6h_round01.plan.json
```

For every lane, the command:

- imports and archives a downloaded result idempotently;
- releases the original reservation when the result file is missing;
- preserves already completed solutions.

Released tasks return to the persistent PostgreSQL queue and can be included
in a shorter retry wave.
