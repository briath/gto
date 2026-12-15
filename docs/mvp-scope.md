# MVP Scope

The first application MVP is:

```text
mvp_btn_bb_srp_flop_30_40bb_v1
```

Human name:

```text
BTN vs BB SRP flop 30/40bb chipEV MVP
```

## In Scope

- Game: NLHE.
- Format: tournament-style chipEV.
- Players: heads-up only.
- Position family: BTN vs BB.
- Street: flop only.
- Board: exactly 3 board cards.
- Acting hero: BTN.
- Action line: BB checks to BTN on the flop.
- Stack depth: effective stack from 25bb through 45bb, bucketed as 30bb or 40bb.
- Trusted exact answer: `source=library` with validated real-solver EV data.

## Out Of Scope

- Preflop, turn, river.
- Any non-BTN-vs-BB position family.
- Multiway.
- ICM, PKO, bubble, ITM, final table.
- Similar solution as exact GTO.
- Mock fallback as exact GTO.
- Any action automation in a live poker client.

## How The App Should Use It

1. Validate the submitted situation through `POST /mvp/check-situation`.
2. If `in_scope=false`, show the blocking reasons and do not market the answer as exact GTO.
3. If `in_scope=true`, call `POST /decision/advice`.
4. Trust the answer as MVP-quality only when the response uses an exact library solution with validated EV-backed solver data.
5. If there is no exact solution, generate/solve more spots for this MVP branch.
