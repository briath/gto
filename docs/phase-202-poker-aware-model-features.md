# Phase 202 - Poker-Aware Model Features

Goal: improve approximate-model signal through poker context instead of weakening quality thresholds.

Implemented:

- Extended shared KNN and MLP feature extraction with:
  - hero pocket pair;
  - paired-board flag;
  - board rank matches;
  - top, middle, and bottom pair indicators;
  - overcard count;
  - combined suit concentration;
  - combined unique ranks;
  - board and combined straight-window density.
- Both offline baselines continue using the same audited splits.
- Exact library lookup remains authoritative.
