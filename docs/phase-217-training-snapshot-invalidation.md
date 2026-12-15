# Phase 217: Training Snapshot Invalidation

The Phase 215 TexasSolver exporter correction changes the meaning of saved
descendant-node EV labels. Existing JSONL training data and approximate-model
experiments remain useful as historical artifacts, but they are not valid
training inputs for a production fallback.

`datasets/solver_training/texas_solver_validated.invalidated.json` records this
state. The unified operator status reports `invalidated` until a new exact
snapshot is exported after the PostgreSQL re-solve queue has completed.
