# Phase 215: Descendant-Node EV Reach Fix

Phase 215 corrects the local TexasSolver EV-export patch for decisions below
the root action node.

## Problem

`dumpActionEvs` evaluated child actions with root opponent reaches even after a
previous action had filtered the opponent range. This could produce a
disagreement between the exported strategy and exported per-action EV at
descendant nodes.

## Fix

- `reConvertJson` now carries both players' reach masses through recursion.
- Each action transition multiplies the acting player's reach by the trained
  average strategy for that action.
- `dumpActionEvs` receives the branch-conditioned opponent reach mass.
- Python output renders TexasSolver `CALL` as the actual amount to call instead
  of `Call 0`.

## Required Follow-Up

Rebuild the Docker TexasSolver binary, rerun real smoke tests, and repair or
re-solve previously stored descendant-node EV rows before treating them as
authoritative.
