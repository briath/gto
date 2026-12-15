# Spot Matching

Spot matching finds a solved spot that is close to the current manual situation when no exact solution exists.

## Real Answer Flags

```json
{
  "allow_similar": true,
  "queue_if_similar": false,
  "min_similarity": 0.65
}
```

- `allow_similar`: enables similar-library lookup.
- `queue_if_similar`: returns the similar answer and also queues an exact solve job.
- `min_similarity`: minimum score from `0.0` to `1.0`.

## Response Fields

```json
{
  "status": "similar",
  "source": "similar_library",
  "similarity_score": 0.82,
  "matched_spot_id": "...",
  "matched_solution_id": "...",
  "match_reasons": ["same street: flop"],
  "match_warnings": ["different exact board cards", "similar answer is not exact GTO"]
}
```

## Current Scoring

The matcher uses weighted poker features:

- street;
- position family;
- action line;
- board texture tags;
- hero hand tags;
- stack depth;
- pot size;
- solver kind;
- settings hash.

Different exact board or hero cards cap the score below 100%.

## Limitations

This is a rule-based v1 matcher. It is useful as a study reference, not as an exact solver answer.
