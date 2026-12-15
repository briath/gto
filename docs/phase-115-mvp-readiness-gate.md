# Phase 115: MVP Readiness Gate

Goal: add a single gate that answers whether the current MVP can be treated as a small GTO-like study product.

## What Was Added

- `GET /mvp/gate`.
- `apps/api/app/core/mvp_gate.py`.
- Gate checks for coverage, exact-ready coverage, primary build, real-solver sources, MVP batch backlog, source safety, and scope clarity.
- Response fields for `status`, `score`, `can_use_for_study`, `can_label_as_gto_like_mvp`, blocking reasons, warnings, and next actions.
- Tests for empty DB, MVP backlog, fake-only data, exact-ready improvement, and neighboring endpoint stability.

## Status Meanings

- `ready`: no failing or warning checks.
- `warning`: no blocking failures, but one or more quality/readiness warnings remain.
- `blocked`: at least one check fails; do not label the app as a GTO-like MVP.

## Gate Thresholds

- Ready coverage: at least 70% of MVP target cells covered.
- Warning coverage: at least 30% of MVP target cells covered.
- Ready exact-ready coverage: at least 50% of MVP target cells exact-ready.
- Warning exact-ready coverage: at least 10% exact-ready.

## Still Not Supported

- Automatic primary build activation.
- Full GTO Wizard-scale certification.
- Exploitability-based score weighting.
- Production auth or user-level release gating.
