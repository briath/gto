# Phase 1: Poker State Engine

The first phase creates a legal off-table poker situation analyzer foundation.

Implemented scope:

- NLHE situation schemas.
- Card, board, stack, player, and action-history validation.
- Derived metrics: effective stack, SPR, amount to call, pot odds, and stack in BB.
- Legal action calculation for common preflop/postflop decision states.
- Deterministic mock decision analysis.
- FastAPI endpoints for validation, legal actions, and mock analysis.

Not implemented yet:

- Real solver integration.
- Screen scraping or poker-client integration.
- Live online play automation.

