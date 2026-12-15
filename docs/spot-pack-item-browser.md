# Spot Pack Item Browser

The item browser exposes saved spot-pack items with lightweight filters.

## Endpoint

```http
GET /spot-packs/{pack_id}/items
```

Query parameters:

- `limit`
- `offset`
- `board_tag`
- `hero_tag`
- `runout_tag`
- `street`

Example:

```http
GET /spot-packs/pack_abc/items?street=turn&runout_tag=overcard&limit=20
```

## Tags

Each item stores tags inside `tags_json`:

```json
{
  "board": ["dry", "rainbow"],
  "hero": ["top_pair"],
  "runout": ["overcard"],
  "action_line": ["turn_barrel"],
  "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
  "street": "turn"
}
```

These tags are also used by filtered batch creation.

## Batch From Filtered Items

```http
POST /spot-packs/{pack_id}/create-batch
```

```json
{
  "include_board_tags": ["wet"],
  "include_hero_tags": ["flush_draw"],
  "include_runout_tags": ["flush_completing"],
  "include_action_line_tags": ["turn_barrel"],
  "street": "turn",
  "skip_existing": true
}
```

The same generated pack can therefore produce several focused worker batches.
