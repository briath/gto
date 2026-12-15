# Phase 18: Spot Pack Generator

Phase 18 adds generated study packs that can feed the batch solver worker.

## Goal

Instead of saving every spot manually, PokerBOT can now create a controlled set of similar study spots:

```text
BTN vs BB flop pack -> spot library -> batch job -> background worker -> solution library
```

This is the first step toward a structured local knowledge base.

## Implemented

- Board texture classifier:
  - dry
  - wet
  - paired
  - monotone
  - two-tone
  - low
  - broadway
  - connected
  - disconnected
- Hero hand bucket classifier/generator:
  - overpair
  - top pair
  - middle pair
  - bottom pair
  - set
  - two pair
  - flush draw
  - straight draw
  - combo draw
  - ace high
  - air
- Spot pack tables:
  - `spot_packs`
  - `spot_pack_items`
- API:
  - `POST /spot-packs/generate`
  - `GET /spot-packs`
  - `GET /spot-packs/{pack_id}`
  - `POST /spot-packs/{pack_id}/create-batch`
- UI:
  - Spot Pack Builder panel
  - texture and hero bucket toggles
  - stack/pot/count controls
  - create batch from generated pack

## Supported Scope

Phase 18 intentionally starts narrow:

- Game: NLHE
- Street: flop
- Position family: BTN vs BB
- Players: heads-up
- EV mode: chipEV path through the configured solver

## Why This Matters

The app now has a path for building a reusable solution library:

1. Generate many representative spots.
2. Create a batch from those spots.
3. Let the background worker solve them.
4. Use saved solutions later for training and fast lookup.

## Current Limits

- The hand bucket classifier is deterministic and practical, not a full poker evaluator.
- Generated packs are limited to BTN vs BB flop spots.
- The UI creates compact starter packs, not full production-size libraries.
- No preflop, ICM, multiway, or final table pack generation yet.

## Next Step

Phase 19 should expand pack generation:

- more position families
- stack-depth presets
- turn/river runout packs
- saved pack templates
- item-level pack preview and filters
