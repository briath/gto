# Phase 219: Remote Exporter Revision Guard

Colab artifacts now carry:

```json
{
  "solver_exporter_revision": "phase215-descendant-reach-v1"
}
```

The remote worker refuses to solve bundles without the current revision. The
PostgreSQL importer refuses to accept results without the current revision.
Old reservations can still be released so their tasks are never trapped.

This prevents pre-Phase-215 cloud outputs from reintroducing invalid
descendant-node EV labels after the local recovery.
