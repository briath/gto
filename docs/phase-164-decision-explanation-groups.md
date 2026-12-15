# Phase 164 - Decision Explanation Groups

Goal: make the answer explanation read like a practical poker advisor.

Implemented:

- `explanation_ru` now lists:
  - plus-EV alternatives;
  - mixed/cautious actions;
  - minus-EV actions;
  - actions to avoid.
- Negative-best spots explicitly say the goal is minimizing losses.
- Similar/fallback answers now get a clean Russian caution message.
- Added tests for grouped Russian explanation text.

Why this matters:

- The user should receive more than a single action label.
- The response now better matches the requested GTO Wizard-like behavior: show what to do, what is acceptable, and what not to do.
