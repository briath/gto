# Phase 232: Current Fill And Colab Handoff

The corrected exact library is filling automatically in PostgreSQL.

Active local processes:

- `scripts/start_kb_mass_fill.ps1`;
- `scripts/start_kb_fill_continuation.ps1`;
- `scripts/start_post_fill_training_refresh_monitor.ps1`;
- `scripts/start_decision_api.ps1`.

The reviewed manifest contains 10000 exact BTN-vs-BB flop chipEV study spots:

- check-to-BTN packs across multiple stack pages;
- BTN facing BB donk 33%;
- BTN facing BB donk 75%;
- BB facing BTN c-bet 33%;
- BB facing BTN c-bet 75%.

For the next Colab run, upload only:

```text
remote_io/pokerbot_colab_worker.zip
remote_io/btn_vs_bb_flop_next_colab_50_revision_guarded_01.json
```

The expected bundle ID is:

```text
remote_bf4904caaa8046eab1e5b344cf0192c0
```

Do not import:

```text
remote_io/pokerbot_remote_result_50_post_reach_fix_01.json
```

It was generated from a pre-guard source archive. The importer rejects it
because it has no `solver_exporter_revision`.

Check progress with:

```powershell
.\scripts\status_pokerbot.ps1 -TailLines 1
```
