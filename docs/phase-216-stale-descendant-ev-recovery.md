# Phase 216: Stale Descendant EV Recovery

Phase 215 fixed branch-conditioned reach propagation in the local TexasSolver
EV exporter. Exact rows created before that fix at descendant paths such as
`root/CHECK` and `root/BET ...` must be solved again.

The recovery tool preserves old records for audit, removes them from exact
answer eligibility by marking them `stale`, and returns linked batch items to
the persistent PostgreSQL queue:

```powershell
python scripts/requeue_stale_descendant_evs.py --before 2026-06-01T12:03:00Z
python scripts/requeue_stale_descendant_evs.py --before 2026-06-01T12:03:00Z --apply
```

The first command is a dry run. The second command applies the recovery.
Previously exported Colab bundles built before Phase 215 must be released and
discarded rather than imported.
