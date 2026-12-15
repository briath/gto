# Phase 222: BB Facing C-Bet Branch Generation

The exact seed generator now supports a second player perspective:

```text
BTN open -> BB call -> flop BB check -> BTN bet 33% -> BB decision
```

TexasSolver action-node ownership is mapped by position (`BB/OOP -> 1`,
`BTN/IP -> 0`) so descendant traversal works for both BTN and BB hero spots.

The adjacent 1000-spot pack is defined in:

```text
config/kb_seed/bb_vs_btn_flop_facing_cbet33_tournament_1000.json
```

It is intentionally not part of the persistent fill manifest until a strict
real one-spot smoke solve validates EV extraction on this deeper branch.
