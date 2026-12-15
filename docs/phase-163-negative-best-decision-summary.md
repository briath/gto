# Phase 163 - Negative Best Decision Summary

Goal: keep the top-level JSON summary honest when the best action has negative EV.

Implemented:

- `summary_ru` now says "best available option" when the best EV is below zero.
- The summary includes the negative EV value.
- Added a regression test for the top-level summary text.

Why this matters:

- The action-level text and the top-level answer should not disagree.
- Users need to know when a spot is damage minimization rather than a clearly profitable action.
