# Phase 34: Fast Recommendation Layer

Phase 34 turns `/real-answer` from a raw analysis lookup into a user-facing decision answer.

## Goal

When the user enters a poker situation, the app should return a compact recommendation object:

- what action is currently preferred;
- how much EV it has in bb;
- how far each alternative is from the best action;
- whether the answer is exact, similar, cached, fallback, or queued;
- how confident the app is in this answer.

## Backend Tasks

1. Add `RecommendationAction` and `RealRecommendation` API schemas.
2. Build `app.core.recommendation_builder`.
3. Attach `recommendation` to `/real-answer` for exact library, cache, similar library, and mock fallback answers.
4. Keep `recommendation=null` for queued, unsupported, and no-solution responses.
5. Rank actions by solver verdict, EV, frequency, and label for deterministic output.
6. Add confidence rules:
   - exact library: base solver confidence;
   - cache: base confidence multiplied by `0.95`;
   - similar solution: base confidence multiplied by similarity score;
   - mock fallback: capped at `0.45`.

## Frontend Tasks

1. Add TypeScript types for `RealRecommendation`.
2. Show a Russian "Рекомендация сейчас" block in `RealAnswerPanel`.
3. Show EV, EV delta, frequency, profitability, confidence, and warning.
4. Keep a fallback display for older/raw analysis responses.

## Why It Matters

This is the first layer that looks like the actual product answer: not "here is JSON from a solver", but "in this spot, this action is preferred, these actions are worse, and this is how reliable the answer is."

## Still Not Solved

- The recommendation is only as good as the underlying solution.
- Similar answers are not exact GTO.
- Mock fallback is still not GTO.
- Confidence is heuristic; it is not yet exploitability or independently validated EV loss.
