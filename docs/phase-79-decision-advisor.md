# Phase 79: Realtime Decision Advisor v1

Phase 79 adds the first user-facing "what should I do now?" layer.

## Goal

The Decision Advisor accepts a current poker situation, normalizes it, asks the existing Real Answer pipeline for an exact or similar solution, and returns a compact recommendation:

- best action;
- EV in big blinds;
- frequency;
- alternatives;
- confidence level;
- warnings when the answer is similar, queued, fallback, or unsupported.

## API

Main endpoint:

```http
POST /decision/recommend
```

The payload is based on `RealAnswerRequest` and adds:

- `actor`: operator label for audit history;
- `request_label`: optional human-readable request label.

Important controls:

- `allow_similar`: permits nearest solved spot when exact is missing;
- `auto_queue`: creates a solver job for missing exact spots;
- `allow_mock_fallback`: permits non-GTO fallback analysis, disabled by default in the backend.

History endpoint:

```http
GET /decision/recent?limit=50&actor=...&status=...&source=...
```

History is stored in `knowledge_base_events` as `decision_advisor_requested`.

## Response Shape

The response contains:

- `status`: ready, similar, queued, unsupported, fallback, no_solution, or error;
- `source`: library, similar_library, cache, queued, mock_fallback, unsupported, none, or error;
- `best_action`: the recommended action when available;
- `actions`: ranked alternatives;
- `confidence`: numeric 0-1 value;
- `confidence_level`: high, medium, low, or unavailable;
- `normalized_spot`: normalized key features used for lookup;
- `warnings`: operator-facing caveats;
- `answer`: the underlying `RealAnswerResponse`.

## Frontend

The page is available at:

```text
/kb/decision-advisor
```

It provides a Russian manual input form for:

- hero cards;
- board cards;
- street;
- positions;
- stacks;
- pot;
- amount to call;
- tournament stage;
- raw action history note;
- exact queue / similar / fallback toggles.

The result panel shows the best action, EV, frequency, alternatives, confidence, warnings, and recent advisor requests.

## Current Limits

This is not a complete GTO Wizard clone yet.

The advisor can only be as strong as the solved knowledge base behind it. Exact solved real-solver results are the highest-quality path. Similar matches are useful with warning. Fallback output is only diagnostic and should not be treated as real GTO.

Unsupported areas remain:

- preflop real solving;
- multiway spots;
- ICM / PKO / final-table EV;
- full realtime screen capture;
- automatic natural-language action parsing into exact solver tree nodes.
