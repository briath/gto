# Phase 182 - Colab Linux Worker

Goal: run reserved exact-solution bundles on a stronger Linux machine or Google Colab session.

Implemented:

- Added a minimal offline worker dependency list.
- Added direct Linux TexasSolver build without Docker:

```bash
scripts/build_texas_solver_linux.sh
```

- Added a Linux remote-bundle runner:

```bash
scripts/run_remote_solver_linux.sh bundle.json result.json
```

- Added `notebooks/pokerbot_colab_solver_worker.ipynb`.
- Added regression tests for the build script, runner, and notebook workflow.

## Colab Workflow

1. Export a queued bundle locally with `scripts/export_remote_solver_bundle.py`.
2. Create a zip archive of the project source, including `third_party/solvers/TexasSolver-console`.
3. Open `notebooks/pokerbot_colab_solver_worker.ipynb` in Colab.
4. Upload the source archive when requested.
5. Upload the bundle JSON when requested.
6. Download `pokerbot_remote_result.json`.
7. Import it locally with `scripts/import_remote_solver_results.py`.

Colab sessions are temporary. Keep bundle sizes conservative at first, such as 25-100 spots, and import each completed result archive before starting the next bundle.
