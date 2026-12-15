# Phase 22: Range-Profile Templates

Phase 22 adds curated range-profile templates to generated spot packs.

## Goal

Spot packs now can describe not only board texture, hero bucket, runout, and action line, but also the IP/OOP ranges that should be used at that node.

Example:

```text
BTN open, BB call
Flop c-bet 33%, BB call
Turn BB checks
BTN decision

Range profile:
IP = BTN continuing range after flop c-bet
OOP = BB flop c-bet call range
```

## Implemented

- Range-profile registry:
  - `btn_vs_bb_srp_flop_default`
  - `btn_vs_bb_srp_flop_cbet_33`
  - `btn_vs_bb_srp_flop_cbet_75`
  - `btn_vs_bb_srp_turn_after_cbet_call`
  - `btn_vs_bb_srp_turn_after_checkback`
  - `btn_vs_bb_srp_river_after_turn_barrel_call`
  - `btn_vs_bb_srp_river_after_turn_checkback`
- Endpoint:

```http
GET /spot-packs/range-profiles
```

- Optional filters:
  - `street`
  - `position_family`
  - `action_line_tag`
- `SpotPackGenerateRequest` field:
  - `range_profile_id`
- Generated item tags now include:
  - `range_profile`
  - `range_profile_name`
  - `range_profile_tags`
- Preview now returns:
  - `range_profile_id`
  - `range_profile_name`
  - `range_profile_tags`
- Quality report now includes:
  - `range_profile_distribution`
- Batch creation can filter by:
  - `include_range_profile_ids`
- When a pack is generated with `range_profile_id`, the backend creates or reuses a derived solver config whose `ip_range` and `oop_range` come from the selected profile.
- UI now includes a range-profile selector and range-profile batch filter.

## Current Limits

- Profiles are curated manually.
- Profiles focus on BTN vs BB single-raised-pot nodes.
- Ranges are hand-authored abstractions, not solver-derived exact node ranges.
- There is no automatic range narrowing after arbitrary action histories yet.

## Phase 23 Follow-Up

Phase 23 added solution-library browsing by node context: street, action line, node path, range profile, board texture, and solved status.
