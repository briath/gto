# Real Answer

Real Answer is the app's unified "what should I do here?" endpoint.

## Endpoint

```http
POST /real-answer
```

## Request

```json
{
  "situation": {},
  "settings": {},
  "solver_kind": "fake_external_solver",
  "config_name": "manual-real-answer",
  "auto_queue": true,
  "allow_mock_fallback": true,
  "allow_similar": true,
  "queue_if_similar": false,
  "min_similarity": 0.65
}
```

## Source Meaning

- `library`: saved solver/library solution. This is the preferred source.
- `cache`: cached analysis from a previous solver/analyze call.
- `similar_library`: nearby saved solution. Useful as a reference, not exact GTO.
- `queued`: no ready answer; solve job was created or a solution is already pending.
- `mock_fallback`: approximate demo answer, not GTO.
- `unsupported`: the current spot is not supported by this mode.
- `none`: no solution was found and no fallback/queue path was allowed.

## Example Response

```json
{
  "status": "ready",
  "source": "library",
  "spot_id": "btn_vs_bb_flop_...",
  "config_id": "fake_external_solver_...",
  "solution_id": "btn_vs_bb_flop_...__fake_external_solver_...",
  "job_id": null,
  "message": "Готовое решение найдено в библиотеке."
}
```

## Important Honesty Rule

`mock_fallback` must never be treated as a real GTO answer. It is useful for UI flow and rough demos only. Real strategic confidence should come from `library` or future real-solver results.

`similar_library` is stronger than mock fallback because it comes from a saved solution, but it is still not exact. Use `queue_if_similar=true` when you want to see the closest known answer now and calculate the exact spot in parallel.

## Recommendation Layer

Phase 34 adds `recommendation` to ready, similar, cache, and fallback answers.

Use `recommendation.recommended_action` as the main user-facing action. Use `recommendation.actions` for ranked alternatives with EV deltas:

- `ev_bb`: action EV in big blinds.
- `ev_delta_from_best`: difference from the best EV action.
- `frequency_percent`: solver or model frequency.
- `profitability_percent`: normalized profitability score.
- `confidence`: source-adjusted confidence.
- `warning`: shown for similar and fallback answers.

Queued, unsupported, and no-solution responses return `recommendation=null`.

## Solver Provenance

Phase 35 adds solver provenance fields to Real Answer:

- `solver_kind`: solver/config family behind the answer.
- `is_real_solver`: true for real solver families such as `texas_solver`.
- `is_demo_solver`: true for fake/mock/demo solver families.
- `quality_status`: saved solution quality status when available.
- `ev_source`: saved EV source when available.

When multiple exact solutions exist for the same spot/settings, Real Answer now sorts candidates in this order:

1. Real solver before demo/fake solver.
2. `validated` or `ok` quality before `warning`, `unknown`, `unsupported`, or `failed`.
3. `texas_solver_action_evs` before approximate, missing, or unknown EV sources.
4. Requested config before other configs only after the quality/source checks above.
5. Newer solution if all previous fields tie.

Similar-library matching uses the same source-quality idea: a validated EV-backed real solution can beat a slightly closer warning/demo match. This keeps Real Answer pointed at the safest source in the local knowledge base.

Use `GET /knowledge-base/inventory` to check which KB build is currently active. After Phase 39, `kb_e24364c48ba9437d` is the active real EV-backed starter build.

Phase 40 adds KB archiving. Real Answer ignores archived-only solutions by default. If a solution is present in both an archived build and an open build, it remains eligible; this protects shared active answers while hiding old demo/diagnostic-only data.

Phase 43 adds explicit primary KB priority. If multiple real validated EV-backed solutions are available, Real Answer prefers a solution that belongs to the current primary build. The current primary build is `kb_8bc973f2432b4239`.
