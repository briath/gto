# Phase 19: Spot Pack Templates And Preview

Phase 19 expands the phase 18 spot pack generator into a more useful library-building tool.

## Implemented

- Spot pack templates:
  - BTN vs BB flop starter
  - SB vs BB flop starter
  - CO vs BTN flop starter
  - BB vs UTG defense flop
  - Dry flops only
  - Wet flops only
- New position families:
  - `BTN_vs_BB`
  - `SB_vs_BB`
  - `CO_vs_BTN`
  - `BB_vs_UTG`
- Stack presets in the UI:
  - 20bb
  - 30bb
  - 40bb
  - 60bb
  - 100bb
- Pack preview endpoint that does not write to the database.
- Pack quality report:
  - total spots
  - unique boards
  - unique hero hands
  - board tag distribution
  - hero tag distribution
  - solved count
  - batchable count
  - warnings
- Batch creation filters:
  - include board tags
  - include hero tags
- Expanded hand buckets:
  - overcards
  - gutshot
  - open-ended straight draw
  - backdoor flush draw
  - backdoor straight draw
  - nut flush draw
  - second pair
  - third pair
  - no made hand

## API

Templates:

```http
GET /spot-packs/templates
```

Preview:

```http
POST /spot-packs/preview
```

Generate from template:

```http
POST /spot-packs/generate-from-template
```

Quality:

```http
GET /spot-packs/{pack_id}/quality
```

Filtered batch:

```http
POST /spot-packs/{pack_id}/create-batch
```

```json
{
  "include_board_tags": ["dry"],
  "include_hero_tags": ["air"],
  "skip_existing": true
}
```

## Current Limits

- Still flop-only.
- Position families are heads-up abstractions, not full preflop action trees.
- The hand bucket classifier is deterministic and testable, but not a full solver-grade evaluator.
- Preview is compact and returns the first generated items, not a paginated explorer.

## Next Step

Phase 20 should add turn/river runout packs and a richer item browser for generated packs.
