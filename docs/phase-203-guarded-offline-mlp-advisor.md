# Phase 203 - Guarded Offline MLP Advisor

Goal: expose the passing MLP experiment for offline inspection without widening application claims.

Implemented:

- Added strict approximate-model scope guard:
  - heads-up only;
  - flop only;
  - hero BTN vs BB;
  - action on hero;
  - BTN 2.5bb open, BB call, BB flop check;
  - no outstanding bet;
  - chipEV only, without ICM or tournament-stage fields.
- Added `scripts/answer_approx_offline.py`.
- Output is explicitly labeled `approximate_offline_experiment`.
- The main decision API remains exact-library-first and does not use this model.
- Added scope regression coverage.

Current holdout metrics after poker-aware features:

- weighted KNN:
  - best-action accuracy: `0.892857`;
  - EV MAE: `0.220748bb`.
- MLP:
  - best-action accuracy: `0.912698`;
  - EV MAE: `0.130856bb`.

Run an offline inspection:

```powershell
python scripts/answer_approx_offline.py examples/decision_json/ready_kb/bb_vs_btn_flop_4c3c2c_ad2d_20bb_bet_e1d517b6.json
```
