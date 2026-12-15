# Phase 21: Action-Line Templates

Phase 21 adds betting-line templates to generated spot packs.

## Goal

Generated spots now include a node-like action line, not only board/runout texture.

Example:

```text
BTN open, BB call
Flop c-bet 33%, BB call
Turn BB checks
BTN decision
```

## Implemented

- Action-line template registry:
  - `flop_probe_check_to_ip`
  - `flop_cbet_33_ip`
  - `flop_cbet_75_ip`
  - `turn_barrel_after_flop_call`
  - `turn_probe_after_flop_checkback`
  - `river_barrel_after_turn_call`
  - `river_probe_after_turn_checkback`
- Endpoint:

```http
GET /spot-packs/action-line-templates
```

- Optional filters:
  - `street`
  - `position_family`
- `SpotPackGenerateRequest` fields:
  - `action_line_template_id`
  - `action_line_tags`
- Generated item tags now include:
  - `action_line`
  - `node_path`
- Preview now returns:
  - `action_line_tags`
  - `node_path`
  - `pot_size`
  - `current_bet`
  - `acting_position`
- Quality report now includes:
  - `action_line_distribution`
  - `node_path_distribution`
- Batch creation can filter by:
  - `include_action_line_tags`
  - `node_path`
- UI now includes an action-line selector and action-line batch filter.

## Current Limits

- Templates are curated manually.
- Action histories are simplified abstractions.
- Templates currently focus on BTN vs BB.
- No full solver tree synchronization yet.

## Phase 22 Follow-Up

Phase 22 introduced range-profile templates tied to position family and action line.
