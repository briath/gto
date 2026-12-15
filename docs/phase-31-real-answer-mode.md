# Phase 31: Real Answer Mode

Phase 31 adds the first unified user flow for: "I enter a poker situation, the app tells me what it can honestly answer right now."

## Backend

New endpoint:

```http
POST /real-answer
```

The endpoint checks answer sources in this order:

1. Saved solution library.
2. Decision cache.
3. Solver queue, if `auto_queue` is enabled.
4. Mock fallback, if `allow_mock_fallback` is enabled.
5. `no_solution` if no answer path is allowed.

## Response Statuses

- `ready`: answer is ready from library or cache.
- `queued`: no ready answer, solver job was queued or a solution is already pending.
- `fallback`: mock/approx answer returned.
- `unsupported`: spot is outside Phase 31 support.
- `no_solution`: no library/cache answer and queue/fallback disabled.
- `error`: reserved for future explicit error responses.

## Phase 31 Support Scope

Supported:

- heads-up spots;
- flop, turn, river;
- exactly 2 hero cards;
- board card counts matching street;
- manual situation input;
- exact solution lookup by `spot_id + config_id`.

Not supported yet:

- nearest-neighbor spot matching;
- waiting for queued solver jobs to finish inside `/real-answer`;
- multiway spots;
- preflop real-answer mode;
- automatic mass solving.

## Frontend

New panel:

```text
RealAnswerPanel
```

It shows status, source, ids, job id, recommendation, alternatives, and warning text when the answer is a mock fallback.
