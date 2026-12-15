# Phase 61: Promotion Preset Recommendation

Goal: help the user choose a safe candidate promotion preset before spending solver time.

## Endpoint

```http
GET /knowledge-base/branch-candidates/{candidate_id}/promotion-preset-recommendation?config_id=...
```

The response includes:

- `recommended_preset_id`;
- `allowed_preset_ids`;
- `blocked_preset_ids`;
- `reason`;
- `warnings`;
- `estimates`;
- `estimated_spots_by_preset`.

## Current Rules

- New candidates start with `smoke`.
- `small` and `standard` are allowed when their generated preview is promotable.
- `broad` is blocked for new candidates.
- `broad` becomes available only for a promoted candidate with a build and no failed items.
- Rejected candidates block all presets.
- Unsupported candidates block all presets and return warnings.

## Recommended Workflow

1. Create or find a branch candidate.
2. Request a preset recommendation.
3. Apply the recommended preset.
4. Preview promotion with the selected preset.
5. Promote only after preview looks useful.
6. Run smoke/chunk/full through the candidate build workflow.

## Why This Matters

The recommendation layer is a guardrail. It prevents accidental large branch creation when the candidate is new, unsupported, rejected, or has failed solver output. This keeps knowledge-base growth controlled and makes the app closer to a production GTO Wizard-like workflow.
