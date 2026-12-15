# Phase 46: Next Expansion Planner

Phase 46 adds a roadmap layer for growing the solution base.

## Goal

After the primary build is healthy, the app should suggest what to solve next instead of forcing manual scope selection.

## New API

Coverage gaps:

```http
GET /knowledge-base/coverage-gaps
```

Shows current primary coverage by:

- board texture;
- hero bucket;
- action line;
- range profile;
- street;
- stack depth;
- position family;
- covered and missing roadmap scopes.

Next expansion recommendations:

```http
GET /knowledge-base/next-expansions
GET /knowledge-base/next-expansions?config_id=<config_id>
```

The response includes:

- `gate_status`: `allowed`, `warning`, or `blocked`;
- `audit_status`;
- selected `config_id`;
- ranked recommendations with priority, risk, estimated spots, new spots, solved spots, and reason.

If the primary audit is broken, recommendations are empty and the gate is blocked.

## Roadmap Scopes

The registry now includes supported next scopes:

- BTN vs BB SRP flop 40bb;
- BTN vs BB SRP flop 20bb;
- BTN vs BB SRP flop c-bet 33 response;
- BTN vs BB SRP turn barrel subset;
- BTN vs BB SRP river barrel subset.

These scopes are intentionally small enough for controlled smoke/chunk runs.

## UI

The Knowledge Base panel now shows:

- coverage gaps;
- next expansion recommendations;
- `Preview` for a recommended scope;
- `Create build` for a recommended scope.

Use `Next expansions` after `Primary audit` is healthy.

## Recommended Workflow

1. Run primary audit.
2. Confirm `Expansion gate: allowed`.
3. Open `Next expansions`.
4. Preview the top recommendation.
5. Create the build.
6. Run a smoke chunk first.
7. Continue in chunks only if readiness remains healthy.
