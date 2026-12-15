# Phase 175 - UTF-8 Decision Client

Goal: send a JSON situation to the running API and read Russian advice cleanly in PowerShell.

Implemented:

- Added `scripts/ask_decision.ps1`.
- Reads input JSON as UTF-8.
- Sends it to `POST /decision/from-json/compact`.
- Requests JSON with UTF-8 charset.
- Configures PowerShell output encoding for readable Russian text.

Example:

```powershell
.\scripts\ask_decision.ps1 -Path examples\decision_json\btn_vs_bb_flop_real_seed_20bb.json
```
