# Phase 55: Candidate Promotion Preview

Goal: preview what a branch candidate would generate before promoting it into a real KB build.

## Endpoint

`POST /knowledge-base/branch-candidates/{candidate_id}/promotion-preview`

Request:

```json
{
  "config_id": "cfg_..."
}
```

## Mapping Rules

Candidate fields become a `SpotPackGenerateRequest`:

- `position_family` -> `position_family`;
- `street` -> `street`;
- `stack_depth` -> `stack_bb`;
- `action_line` -> `action_line_tags`;
- `recommended_scope_name` -> `name`.

Default generation settings:

- `pot_bb`: `6.5`;
- `board_textures`: `dry`, `wet`, `paired`;
- `hero_buckets`: `top_pair`, `flush_draw`, `air`;
- `runout_textures`: `blank`, `overcard`, `flush_completing`;
- `max_boards`: `6`;
- `hands_per_board`: `3`;
- `max_runouts_per_board`: `1`.

## Promotion Gate

`can_promote=false` when:

- candidate is `rejected`;
- candidate uses unsupported position family/street/stack shape;
- generated preview has zero spots;
- spot generation fails.

Warnings are returned for:

- already promoted candidates;
- unknown action-line tags;
- large previews;
- unsupported generator shapes.

## Why This Matters

Phase 55 lets us inspect the cost and usefulness of a missing branch before spending solver time. Phase 56 can use this preview to promote a candidate into an actual spot pack and KB build.
