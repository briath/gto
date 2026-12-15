# Phase 211: Unified Training Snapshot Status

Phase 211 includes approximate-model training snapshot freshness in the main
operator status command.

## Command

```powershell
.\scripts\status_pokerbot.ps1 -TailLines 1
```

The report now covers:

- API liveness;
- PostgreSQL exact-solution counts;
- local and continuation fill workers;
- Colab bundle state;
- exact training-snapshot freshness;
- recent fill log lines.
