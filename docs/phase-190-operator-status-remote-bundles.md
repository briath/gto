# Phase 190 - Operator Status Remote Bundles

Goal: show local and Colab fill state in one operator command.

Implemented:

- `scripts/status_pokerbot.ps1` now runs the remote bundle audit.
- The status output includes:
  - active cloud reservations;
  - expired bundles requiring attention;
  - result-ready bundles;
  - database status counts per bundle.
- Expired reservations produce `remote_bundles_attention_required=true`.

Usage:

```powershell
.\scripts\status_pokerbot.ps1
```
