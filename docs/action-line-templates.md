# Action-Line Templates

Action-line templates describe betting nodes for generated study packs.

## Endpoint

```http
GET /spot-packs/action-line-templates
```

Optional filters:

```http
GET /spot-packs/action-line-templates?street=turn&position_family=BTN_vs_BB
```

## Generate With A Template

```json
{
  "street": "turn",
  "position_family": "BTN_vs_BB",
  "action_line_template_id": "turn_barrel_after_flop_call"
}
```

The generated item stores:

```json
{
  "action_line": ["turn_barrel", "flop_cbet_called", "check_to_ip"],
  "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN"
}
```

## Batch Filter

```json
{
  "include_action_line_tags": ["turn_barrel"],
  "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
  "skip_existing": true
}
```

## Why It Matters

This makes packs closer to solver nodes:

```text
board + runout + hero bucket + action line + node path
```

That is the structure needed for GTO Wizard-like browsing and training.

Phase 22 builds on this by letting each action line use a compatible range profile, so the solver config reflects the ranges that reached the selected node.
