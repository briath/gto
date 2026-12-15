# Spot Pack Generator

The spot pack generator creates study spots and stores them in the spot library.

## API Flow

List templates:

```http
GET /spot-packs/templates
```

Preview a pack without saving:

```http
POST /spot-packs/preview
```

Create a pack:

```http
POST /spot-packs/generate
```

```json
{
  "name": "BTN vs BB flop starter pack",
  "position_family": "BTN_vs_BB",
  "street": "turn",
  "config_id": "config_...",
  "stack_bb": 30,
  "pot_bb": 6.5,
  "board_textures": ["dry", "wet", "paired"],
  "runout_textures": ["blank", "overcard"],
  "hero_buckets": ["top_pair", "flush_draw", "air"],
  "max_boards": 12,
  "max_runouts_per_board": 2,
  "hands_per_board": 2,
  "action_line_template_id": "turn_barrel_after_flop_call",
  "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call"
}
```

Create a batch from a pack:

```http
POST /spot-packs/{pack_id}/create-batch
```

```json
{
  "skip_existing": true
}
```

Create a filtered batch:

```json
{
  "include_board_tags": ["dry"],
  "include_hero_tags": ["top_pair", "air"],
  "include_runout_tags": ["overcard"],
  "include_action_line_tags": ["turn_barrel"],
  "include_range_profile_ids": ["btn_vs_bb_srp_turn_after_cbet_call"],
  "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
  "street": "turn",
  "skip_existing": true
}
```

## Generated Situation Shape

The current generator creates:

- BTN vs BB, SB vs BB, CO vs BTN, and BB vs UTG heads-up abstractions
- heads-up
- flop, turn, and river
- configurable stack and pot
- optional action-line templates and range-profile templates
- chipEV-compatible solver input

When `range_profile_id` is provided, the saved pack receives a derived solver config whose IP/OOP ranges come from the selected profile. Batch solves created from that pack therefore use the profile ranges automatically.

## Deduplication

The pack id is derived from normalized generation parameters. Repeating the same request returns the same pack instead of duplicating it.

Spot definitions are also deduplicated through the existing `spot_id` logic.

## Searching Generated Solutions

After a pack is generated and solved, Phase 23 exposes generated items and saved answers through:

```http
POST /spot-library/search
```

Search can filter by board tags, hero tags, runout tags, action-line tags, node path, range profile, solved status, and quality status.

## Safety Boundary

Spot packs are for off-table study and local solution-library building. They do not connect to poker clients or automate live decisions.
