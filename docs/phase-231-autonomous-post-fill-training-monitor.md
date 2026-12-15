# Phase 231: Autonomous Post-Fill Training Monitor

The long-running exact fill can now hand off automatically to the offline AI
refresh pipeline.

Start the hidden monitor once:

```powershell
.\scripts\start_post_fill_training_refresh_monitor.ps1
```

It polls the manifest-gated refresh command. While exact packs remain
incomplete it waits. After all packs complete it runs the corrected JSONL
export, shadow split, offline MLP experiment, comparison, quality gate, and
model manifest exactly once.

The unified operator status now shows the monitor PID.
