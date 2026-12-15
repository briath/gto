# Phase 13: Visual Range Matrix

Phase 13 adds a 13x13 visual range editor and canonical backend range ordering.

## Implemented

- Frontend `RangeMatrixEditor`.
- IP/OOP tabs.
- 13x13 poker hand grid:
  - diagonal: pairs
  - upper triangle: suited hands
  - lower triangle: offsuit hands
- Cell intensity reflects weight:
  - `100%`
  - `75%`
  - `50%`
  - `25%`
  - `0%`
- Click cycles a hand through weights.
- Right-click paints the currently selected quick weight.
- Textarea and matrix stay synchronized through parser/stringifier utilities.
- Backend canonicalizes range strings for stable cache keys.

## Backend Canonicalization

Examples:

```text
AKs,AA,AQs:1.0,KQ:0.50 -> AA,AKs,AQs,KQ:0.5
```

This prevents duplicate solver jobs for equivalent range strings.

## Current Limits

- No drag painting yet.
- No shorthand expansion such as `22+`.
- No per-combo card-specific range editor.
- The matrix represents rank classes, not exact suited combos.
