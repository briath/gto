# Offline JSON Analysis Runbook

PokerBOT currently answers solved off-table BTN vs BB flop chipEV situations
from the persistent PostgreSQL exact-solution library.

## One JSON Through The Running API

```powershell
.\scripts\ask_decision.ps1 `
  -Path examples\decision_json\ready_kb\bb_vs_btn_flop_4c3c2c_ad2d_20bb_bet_e1d517b6.json
```

## One JSON Directly Through PostgreSQL

```powershell
python scripts/answer_from_json.py `
  examples/decision_json/ready_kb/bb_vs_btn_flop_4c3c2c_ad2d_20bb_bet_e1d517b6.json `
  --compact
```

## Batch Exact Coverage Check

```powershell
python scripts/answer_json_batch.py `
  examples/decision_json/ready_kb `
  --exact-only `
  --fail-on-missing `
  --output reports/ready_kb_batch_answers.json
```

## Runtime Status

```powershell
.\scripts\status_pokerbot.ps1 -TailLines 1
```

## Current Boundary

The exact library is growing in the background. The reviewed manifest now
targets 10000 BTN vs BB flop chipEV study spots across check-to-BTN, donk-bet,
and BB-facing-c-bet branches. Preflop, turn, river, ICM, PKO, multiway, and
broad position-family coverage still require future exact-solver packs.

The approximate MLP is an offline experiment only. It is not used as an exact
answer when PostgreSQL does not contain a solved spot.
