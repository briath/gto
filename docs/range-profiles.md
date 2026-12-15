# Range Profiles

Range profiles are curated IP/OOP range presets for generated study packs.

They are not a full automatic GTO range-reconstruction engine yet. They are the first practical layer that lets generated spots use different ranges for different nodes.

## Endpoint

```http
GET /spot-packs/range-profiles
```

Optional filters:

```http
GET /spot-packs/range-profiles?street=turn&position_family=BTN_vs_BB&action_line_tag=turn_barrel
```

## Generate With A Profile

```json
{
  "street": "turn",
  "position_family": "BTN_vs_BB",
  "action_line_template_id": "turn_barrel_after_flop_call",
  "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call"
}
```

When a pack is saved with `range_profile_id`, the backend creates or reuses a solver config whose ranges come from that profile:

```text
base solver config + range profile -> derived solver config
```

The pack stores the derived `config_id`, so batch solves from that pack use the profile ranges automatically.

## Stored Item Tags

```json
{
  "range_profile": "btn_vs_bb_srp_turn_after_cbet_call",
  "range_profile_name": "BTN vs BB SRP: turn after flop c-bet call",
  "range_profile_tags": ["srp", "btn_vs_bb", "turn", "turn_barrel"]
}
```

## Batch Filter

```json
{
  "include_range_profile_ids": ["btn_vs_bb_srp_turn_after_cbet_call"],
  "skip_existing": true
}
```

## Why It Matters

For a GTO Wizard-like library, the same hand and board are not enough. A solver answer depends heavily on the ranges that reached the node.

The new study key is now closer to:

```text
board + runout + hero bucket + action line + node path + range profile
```

Phase 23 uses `range_profile` as a first-class search filter in `/spot-library/search`.
