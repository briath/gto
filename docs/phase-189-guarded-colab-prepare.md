# Phase 189 - Guarded Colab Bundle Prepare

Goal: prepare cloud work without accidentally over-reserving the local queue.

Implemented:

- Added `scripts/prepare_colab_bundle.py`.
- Before export, the command audits `remote_io`.
- It blocks preparation when:
  - an expired reservation needs attention;
  - an active cloud bundle already exists;
  - the target output filename already exists.
- Explicit concurrent cloud work remains available through `--allow-concurrent`.
- Default lease is 24 hours.
- Added regression coverage.

Example:

```powershell
python scripts/prepare_colab_bundle.py `
  --batch-id 4 `
  --output-name btn_vs_bb_flop_deep_colab_50_03.json `
  --worker-id colab-deep-03 `
  --max-items 50
```
