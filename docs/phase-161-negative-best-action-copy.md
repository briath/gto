# Phase 161 - Negative Best Action Copy

Goal: make recommendations honest when every available action is losing.

Implemented:

- If the best action has negative EV, the Russian action summary now says it is the best available but still negative.
- The copy describes it as the least losing option instead of implying the action is profitable.
- Added a regression test for negative best EV summaries.

Why this matters:

- Solver output can produce spots where all legal actions have negative EV in the current abstraction.
- A GTO-like advisor must distinguish "best action" from "profitable action".
