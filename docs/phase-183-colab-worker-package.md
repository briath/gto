# Phase 183 - Colab Worker Package

Goal: create a repeatable, secret-free source archive for the Colab notebook.

Implemented:

- Added `scripts/create_colab_worker_package.py`.
- The package includes:
  - the minimal API Python runtime;
  - the remote solve CLI;
  - Linux build and runner scripts;
  - TexasSolver-console sources.
- The package excludes local secrets and bulky runtime artifacts:
  - `.env` files;
  - SQLite databases;
  - logs;
  - Git metadata;
  - build/install caches;
  - solver runs.
- Added archive-content regression coverage.

Create the archive locally:

```powershell
python scripts/create_colab_worker_package.py
```

Upload `remote_io/pokerbot_colab_worker.zip` in the Colab notebook.
