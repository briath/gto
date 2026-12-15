# Decision Contract

`POST /decision/advice` is the stable application-facing contract for "situation -> poker advice".

## Request

The endpoint accepts the same payload as `POST /decision/recommend`:

- `situation`: current poker situation.
- `settings`: solver settings/ranges/bet tree.
- `solver_kind`, `solver_version`, `config_name`.
- `auto_queue`: queue exact solve when no answer exists.
- `allow_mock_fallback`: allow preliminary non-GTO fallback.
- `allow_similar`: allow nearest solved spot.
- `queue_if_similar`: queue exact solve even when a similar answer is shown.
- `actor` and `request_label`: operator/history metadata.

## Response

Important fields:

- `best_action`: best available action, or `null` when no answer exists.
- `actions`: ranked action options with EV, frequency, profitability, verdict, and category.
- `legal_actions`: legal action labels from the solved/analysis layer when available.
- `source`: machine-readable source.
- `source_label_ru`: Russian source label for UI.
- `summary_ru`: short user-facing recommendation.
- `explanation_ru`: longer Russian explanation.
- `warnings`: quality/scope warnings.
- `next_steps`: what to do when the answer is similar, queued, fallback, or missing.
- `advisor_response`: full lower-level advisor response for debugging.

## Source Meanings

- `library`: exact solved spot from local database.
- `similar_library`: nearest saved solved spot, not exact GTO.
- `cache`: cached analysis for the normalized situation.
- `queued`: exact spot has been queued for solver.
- `mock_fallback`: preliminary fallback, not true GTO.
- `none`: no ready answer.
- `unsupported`: outside current solver scope.

## Action Categories

- `best`: best action by current EV/frequency strategy.
- `plus_ev`: playable plus-EV alternative.
- `mixed`: mixed strategy action.
- `minus_ev`: action is worse or negative relative to best.
- `unavailable`: action has no reliable score.
