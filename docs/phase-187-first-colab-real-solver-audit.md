# Phase 187 - First Colab Real Solver Audit

Date: 2026-06-01.

Goal: validate the cloud-assisted TexasSolver path with real offline results.

Observed:

- Colab returned `pokerbot.remote-solver-result.v1`.
- Bundle: `remote_491abb6352544c958adea39f214b6e87`.
- Results: 25 done, 0 failed.
- Provenance: 25 `texas_solver_action_evs`, 25 marked as real solver output.
- Quality: 22 validated, 3 warning.
- Colab runtime:
  - 2 workers;
  - wall time: 3632.955 seconds;
  - average task duration: 284.779 seconds;
  - median task duration: 290.546 seconds.

Import outcome:

- The original lease had expired before the downloaded result was imported.
- The local worker had already solved the same 25 spots.
- Idempotent import correctly returned:
  - imported: 0;
  - skipped: 25;
  - failed: 0.

Conclusion:

- The Colab protocol and real Linux TexasSolver worker are valid.
- This Colab runtime was slower per spot than the local Docker worker, but it remains useful as an additional parallel channel.
- Future bundles use a longer lease and should be imported immediately after download.

Next cloud bundle:

```text
remote_io/btn_vs_bb_flop_deep_colab_50_02.json
```

It reserves 50 additional deep-stack tasks with a 24-hour lease.

After Colab downloads the next result file, place it in `remote_io` and import it immediately:

```powershell
python scripts/import_remote_solver_results.py --input remote_io\pokerbot_remote_result.json
```
