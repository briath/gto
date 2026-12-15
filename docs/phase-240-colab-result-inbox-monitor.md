# Phase 240: Colab Result Inbox Monitor

A hidden local monitor can periodically import downloaded off-table Colab
results after they are moved into `remote_io`:

```powershell
.\scripts\start_colab_result_inbox_monitor.ps1
```

The inbox importer recognizes already archived bundle IDs, so repeated scans
remain idempotent. The unified runtime status command reports whether the
monitor is alive:

```powershell
.\scripts\status_pokerbot.ps1
```
