# Phase 20: Turn/River Runout Packs

Phase 20 extends spot pack generation from flop-only packs to turn and river runout packs.

## Implemented

- Runout classifier:
  - `blank`
  - `brick`
  - `overcard`
  - `flush_completing`
  - `straight_completing`
  - `pairing_board`
  - `low_card`
  - `broadway`
  - `same_suit`
- Turn runout generation from flop boards.
- River runout generation from flop boards through turn+river combinations.
- Generic heads-up spot builder for flop, turn, and river.
- Spot pack generation for:
  - flop
  - turn
  - river
- Turn/river templates:
  - BTN vs BB turn blanks
  - BTN vs BB turn overcards
  - BTN vs BB flush-completing turns
  - BTN vs BB paired turn boards
  - BTN vs BB river blank runouts
  - BTN vs BB river scary runouts
- Spot pack item browser endpoint:

```http
GET /spot-packs/{pack_id}/items
```

- Item filters:
  - `limit`
  - `offset`
  - `board_tag`
  - `hero_tag`
  - `runout_tag`
  - `street`
- Filtered batch creation by runout tags and street.
- Quality report fields:
  - `runout_tag_distribution`
  - `street_distribution`
  - `turn_count`
  - `river_count`

## Current Scope

The generated turn/river spots are still simplified heads-up abstractions:

- villain checks current street;
- hero acts;
- action tree comes from solver settings;
- preflop/flop/turn history is not yet a full realistic line tree.

That is enough for building structured study packs, but not yet enough for full GTO Wizard node fidelity.

## Next Step

Phase 21 should introduce action-line templates:

- flop c-bet/check lines;
- turn barrel/check-back lines;
- river bet/check lines;
- pack generation by node path, not only by board/runout texture.
