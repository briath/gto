# Solver Quality Report

Adapter: `texas_solver`

## Spot: btn_bb_flop_6s5s4d

Board: `6s, 5s, 4d`

Quality status: `validated`

EV source: `texas_solver_action_evs`

| Action | Frequency | EV bb | Verdict |
|---|---:|---:|---|
| Check | 100.00% | -0.0234 | best |
| Bet 31% pot | 0.00% | -0.4292 | bad |
| Bet 77% pot | 0.00% | -1.0376 | bad |

## Spot: btn_bb_flop_ah7d2c

Board: `Ah, 7d, 2c`

Quality status: `validated`

EV source: `texas_solver_action_evs`

| Action | Frequency | EV bb | Verdict |
|---|---:|---:|---|
| Check | 100.00% | -0.3491 | best |
| Bet 31% pot | 0.00% | -0.4626 | bad |
| Bet 77% pot | 0.00% | -0.8940 | bad |

## Spot: btn_bb_flop_askd3c

Board: `As, Kd, 3c`

Quality status: `validated`

EV source: `texas_solver_action_evs`

| Action | Frequency | EV bb | Verdict |
|---|---:|---:|---|
| Check | 98.56% | -0.4574 | best |
| Bet 31% pot | 0.23% | -0.7264 | bad |
| Bet 77% pot | 1.21% | -0.8375 | bad |

## Spot: btn_bb_flop_jsts8s

Board: `Js, Ts, 8s`

Quality status: `validated`

EV source: `texas_solver_action_evs`

| Action | Frequency | EV bb | Verdict |
|---|---:|---:|---|
| Bet 77% pot | 99.98% | +6.4719 | best |
| Bet 31% pot | 0.02% | +6.1188 | best |
| Check | 0.00% | +2.7599 | best |

## Spot: btn_bb_flop_qhqd4c

Board: `Qh, Qd, 4c`

Quality status: `warning`

EV source: `texas_solver_action_evs`

| Action | Frequency | EV bb | Verdict |
|---|---:|---:|---|
| Check | 22.51% | +0.2866 | best |
| Bet 31% pot | 0.02% | +0.0423 | mixed |
| Bet 77% pot | 77.48% | -0.0577 | minus_ev |

Warnings:
- High-frequency action is not close to best EV: Bet 77% pot (0.34bb below best).
