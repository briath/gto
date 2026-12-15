# Phase 14: Turn/River Chance Traversal

Phase 14 extends the real solver parser beyond a single flop action node.

## Implemented

- `SolverSettings.dump_rounds`.
- Automatic minimum dump depth:
  - flop: `1`
  - turn: `2`
  - river: `3`
- TexasSolver translation uses only the first 3 board cards as the flop root.
- Parser can traverse TexasSolver `chance_node` via `dealcards`.
- Turn traversal uses the 4th board card.
- River traversal uses the 4th and 5th board cards.
- Capability now allows heads-up flop/turn/river chipEV spots.
- Quality checks mark unresolved chance cards as `unsupported`.

## Example Path

For a turn spot:

```text
board = Qh 7s 3d Ah
path = root/BET 2.000000/CALL/Chance:Ah
```

For a river spot:

```text
board = Qh 7s 3d Ah 2c
path = root/BET 2.000000/CALL/Chance:Ah/CHECK/Chance:2c
```

## Important Design Choice

TexasSolver still builds from the flop root:

```text
set_board Qh,7s,3d
```

The full current board is used only by the parser to select chance-node children.

## Still Limited

- Turn/river support depends on `dump_rounds` and the solver JSON containing the needed `dealcards`.
- River traversal is experimental.
- Huge dump depths can produce large JSON.
- Preflop solving is still unsupported.
