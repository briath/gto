# Real Recommendations

`RealRecommendation` is the normalized decision layer returned by `/real-answer`.

## Response Shape

```json
{
  "recommended_action": {
    "action_type": "bet",
    "label": "Bet 4.5",
    "amount": 4.5,
    "ev_bb": 2.4,
    "ev_delta_from_best": 0.0,
    "frequency_percent": 65.0,
    "profitability_percent": 12.0,
    "verdict": "best",
    "is_best": true,
    "is_plus_ev": true,
    "is_minus_ev": false
  },
  "best_ev_bb": 2.4,
  "best_frequency_percent": 65.0,
  "profitability_percent": 12.0,
  "confidence": 0.9,
  "source": "library",
  "status": "ready",
  "is_exact": true,
  "is_similar": false,
  "is_fallback": false,
  "similarity_score": null,
  "warning": null,
  "actions": []
}
```

## Source Rules

- `library`: best current source; saved exact solution.
- `cache`: ready cached answer; slightly lower confidence than library.
- `similar_library`: useful reference from a nearby saved spot; not exact GTO.
- `mock_fallback`: demo/rough answer; never treat as GTO.
- `queued`, `unsupported`, `none`: no recommendation until a valid solution exists.

## Confidence Rules

- Exact library uses solver analysis confidence.
- Cache uses `confidence * 0.95`.
- Similar library uses `confidence * similarity_score`.
- Mock fallback uses `min(confidence, 0.45)`.

## User-Facing Rule

The UI should prefer `answer.recommendation` over raw `answer.analysis`. Raw analysis remains available for debugging and compatibility, but the recommendation is the product-level answer.
