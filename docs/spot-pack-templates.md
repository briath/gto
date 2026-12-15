# Spot Pack Templates

Templates are reusable generation presets for study packs.

## Supported Templates

- `btn_bb_flop_starter`
- `sb_bb_flop_starter`
- `co_btn_flop_starter`
- `bb_utg_defense_flop`
- `dry_flops_only`
- `wet_flops_only`
- `btn_bb_turn_blanks`
- `btn_bb_turn_overcards`
- `btn_bb_flush_completing_turns`
- `btn_bb_paired_turn_boards`
- `btn_bb_river_blank_runouts`
- `btn_bb_river_scary_runouts`

Use:

```http
GET /spot-packs/templates
```

Then generate:

```http
POST /spot-packs/generate-from-template
```

```json
{
  "template_id": "btn_bb_flop_starter",
  "config_id": "config_...",
  "name": "My BTN vs BB pack"
}
```

## Preview First

Use preview before saving:

```http
POST /spot-packs/preview
```

Preview returns generated items and a quality summary but does not write to the database.

## Quality Report

Use:

```http
GET /spot-packs/{pack_id}/quality
```

The report helps decide whether a generated pack is worth sending to the worker.

## Batch Filters

Create a smaller batch from a pack:

```json
{
  "include_board_tags": ["wet", "two_tone"],
  "include_hero_tags": ["flush_draw", "combo_draw"],
  "skip_existing": true
}
```

This lets the same pack serve several focused study sessions.
